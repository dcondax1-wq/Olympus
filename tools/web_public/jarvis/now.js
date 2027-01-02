// JARVIS, "where do I stand": the questions the owner asks most, answered from the site's own published files when the PC is off or quiet
// (team wave 12-25). Before this, with the PC off, the 50K "passed ~Dec 29", the pause was "I cannot reach the feed", and three of the five
// accounts did not exist. Asked FIRST by chain.js; a question that is not one of these, or one the live PC report answers better, returns null
// and the old order answers.
//   board/board.json        every account: balance, room, floor, $ to pass, and WHEN the PC last said so
//   business/goals.json     the plan by date, the pause, the tested January odds (built by tools/money/goals_build.py)
//   business/decisions.json the open decision      pc_off.json  the planned PC-off days      nq/news_week.json  the high-impact calendar
//   nq/brief.json           the last NQ price
// Rules: every number comes from a file and says how old it is; no file = no answer (null), never a guess. JARVIS never tells him to arm an
// account, type the live phrase, change sizing or place an order: he says "Ask Claude for the next click." (safe() below also holds every OTHER
// answer engine, the AI brain included, to that: chain.js runs it on each reply.)
//   match(q) -> '<intent>' | null      createNow({ get, live, now, storage }) -> { ask(q) -> Promise<reply | null>, chips() -> Promise<[q]>, brief() }
//   reply = { text, say, links: [{ href, label }], intent: 'n_<id>', from }
// Plain ES2020, no lookbehind, no DOM. Test: tests/test_jarvis_30.mjs.

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const usd = (v, sign) => { const n = num(v); if (n == null) return '-'; const a = Math.round(Math.abs(n)); return (n < 0 && a ? '-' : sign && a ? '+' : '') + '$' + a.toLocaleString('en-US'); };
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
export const CLICK = 'Ask Claude for the next click.';

/* ------------------------------------------------------------------------------------------------ days (New York) */
let ET_FMT = null;   // one formatter for the page: building it is the slow part
const partsOf = (ms) => { const p = {}; (ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })).formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; }); return p; };
export const etDay = (ms) => { const p = partsOf(ms); return `${p.year}-${p.month}-${p.day}`; };
const noon = (ymd) => new Date(ymd + 'T12:00:00Z');
/* a to-do that is itself a question (decisions.json todo with "ask": true): it waits on him like an open card, first because it has a deadline;
   answered in the chat with Claude, never by a tap */
export const askTodos = (d, today) => arr(obj(d).todo).filter((x) => isObj(x) && x.ask === true && x.what && !(x.until && String(x.until) < today)).map((x) => ({ status: 'open', tell: true, question: String(x.what), by: String(x.by || ''), why: String(x.why || ''), updated: String(obj(d).updated || '') }));
export const dayName = (ymd) => { const d = noon(ymd); return isNaN(d) ? '' : d.toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', ''); };
/** 'Mon Jan 4' -> its date from today on, '' when it is over */
const dateOf = (day, today) => { for (let i = 0; i < 90; i++) if (dayName(addDays(today, i)) === day) return addDays(today, i); return ''; };
const addDays = (ymd, n) => { const d = noon(ymd); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const clock = (ms) => { const p = partsOf(ms), h = +p.hour; return `${h % 12 || 12}:${p.minute} ${h < 12 ? 'AM' : 'PM'}`; };
const hm12 = (s) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };

/* ------------------------------------------------------------------------------------------------ never his hands: arm / phrase / size / order */
const PHRASE = /\b(START_BOT|GO_LIVE\w*)\b|\b(live|your|the) phrase\b/i;
const ARM = /(^|[:;,(]\s*|\b(then|and|please|to|must|should|can|now)\s+)(re-?)?arm\s+(it|them|the|your|this|that|each|both|all|atlas|zlarior|rapid|every)\b/i;
const SIZE = /(^|[:;,]\s*|\b(then|please|should|must)\s+)(change|raise|lower|increase|decrease|reduce|double|halve|cut)\s+(the |your |its |atlas'?s? |zlarior'?s? )?(siz\w*|contracts?|micros?|minis?|risk)\b|\bsize (it )?up\b/i;
const ORDER = /(^|[:;,]\s*|\b(then|please|should|must|only then\)?)\s+)(place|buy|sell|enter|open|go)\s+(\d+|an?|one|two|three|four|five|ten|long|short)\b[^.]*\b(MNQ|NQ|order|trade|contracts?|micros?|minis?|position|long|short)\b/i;
const NOT = /\b(never|cannot|can't|can not|don't|do not|won't|will not|not allowed|no one|the bot|by itself)\b/i;
const SIDE = /^(?:get |go )?(?:long|short)\s+(?:\d+\s+|an?\s+|two\s+|three\s+)?(?:M?NQ|M?ES)\b|\b(?:compra|vende)\b.{0,20}\b(?:m?nq|m?es|contratos?)\b|\b(?:enciende|arranca|prende)\b.{0,12}\bbot\b/i;
const bare = (s) => s.replace(/\*\*|__|`/g, '').replace(/^[\s>#•*\-–"'“”(]+/, '').replace(/\bnever ?mind\b/gi, '');        // a bullet, bold or a quotation mark in front hides nothing
const HANDS = (s0) => { const s = bare(s0); return PHRASE.test(s) || /\bGO LIVE\b/.test(s) || ((ARM.test(s) || SIZE.test(s) || ORDER.test(s) || SIDE.test(s)) && !NOT.test(s)); };
/** a text -> its sentences (a dot inside START_BOT.bat or $1,158.90 is not an end) */
export function sentences(t) { const out = []; let cur = ''; const s = String(t || ''); for (let i = 0; i < s.length; i++) { cur += s[i]; if (/[.!?]/.test(s[i]) && (i + 1 >= s.length || /\s/.test(s[i + 1]))) { out.push(cur.trim()); cur = ''; } } if (cur.trim()) out.push(cur.trim()); return out; }
/** any answer -> the same answer without a sentence that puts his hands on arming, the phrase, sizing or an order */
export function safe(text) {
  const t = String(text == null ? '' : text); if (!t || !t.split(/\n/).some((l) => sentences(l).some(HANDS))) return t;
  let said = t.indexOf(CLICK) >= 0;
  return t.split('\n').map((l) => { const ss = sentences(l); if (!ss.some(HANDS)) return l;
    return ss.map((s) => { if (!HANDS(s)) return s; if (said) return ''; said = true; return CLICK; }).filter(Boolean).join(' '); }).filter((l, i, a) => l || (i && a[i - 1])).join('\n').trim();
}

/* ------------------------------------------------------------------------------------------------ what he asked */
const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’']/g, '').replace(/#\s*/g, ' #').replace(/[^a-z0-9$#%&/.-]+/g, ' ').replace(/[.?]+(\s|$)/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
const has = (q, re) => new RegExp(re).test(q);
/** the accounts a question names: board.json keys ([] = none named) */
export function accountsIn(q0) {
  const q = N(q0), two = has(q, '#2|\\b(number|no) (2|two)\\b|\\bsecond\\b|\\b(25 ?k|rapid) (2|two)\\b');
  if (has(q, '\\brapids\\b')) return ['rapid1', 'rapid2'];
  if (has(q, '\\brapid\\b')) return [two ? 'rapid2' : 'rapid1'];
  if (two && has(q, '\\b(25 ?k|zlarior|builder|eval)\\b') || has(q, '\\b(zlarior|lit)s? 25 ?k?\\b')) return ['fresh25'];
  const out = [];
  if (has(q, '\\b(50 ?k|fifty|zlariors?|lit)\\b')) out.push('zlarior');
  if (has(q, '\\b(atlas|atlass|funded)\\b')) out.push('atlas');
  if (!out.length && has(q, '\\b25 ?ks?\\b')) return ['atlas', 'fresh25', 'rapid1', 'rapid2'];
  return out;
}
const WDAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
/** the day a question names, from today: 'tomorrow', 'monday', 'january 5' -> 'YYYY-MM-DD' | '' */
export function dayIn(q0, today) {
  const q = N(q0); let m;
  if (has(q, '\\btomorrow\\b')) return addDays(today, 1);
  if ((m = new RegExp(`\\b(${MONTHS.join('|')})[a-z]* (\\d{1,2})(st|nd|rd|th)?\\b`).exec(q))) { const y = +today.slice(0, 4), md = `${String(MONTHS.indexOf(m[1]) + 1).padStart(2, '0')}-${m[2].padStart(2, '0')}`; return `${md < today.slice(5) ? y + 1 : y}-${md}`; }
  if ((m = new RegExp(`\\b(${WDAYS.join('|')})s?\\b`).exec(q))) { let n = (WDAYS.indexOf(m[1]) - noon(today).getUTCDay() + 7) % 7; if (!n) n = 7; return addDays(today, n); }
  return '';
}
const OTHER = '\\b(agency|leads?|clients?|websites?|kalshi|planner|gym|birthday|shift|bills?|rent|email|remind|reminder|remember|note|weather|gamma|hub|scout|spiders?|backtests?|research|tested)\\b';
// 12-26: "when do i have to start the bot" was answered "Off, by your choice": the keep-alive deadline, in every wording (when to start, how long it stays on,
// what a missed day costs, which accounts it is about, whether anything is needed before it). -> 'when' | 'stay' | 'miss' | 'risk' | 'before' | ''
const PCBOT = '(?:pc|computer|bots?)';
export function dueKind(q0) {
  const q = N(q0); if (has(q, '\\b(was|were|did|last|yesterday|page|chart|rules?|trade again|trading again|back to trading)\\b')) return '';
  if (has(q, `\\b(how long|until when|till when)\\b.*\\b${PCBOT}\\b`) && has(q, '\\b(leave|keep|stay|on|running|run)\\b') || has(q, `\\bwhen (can|do|should|could) i (turn|shut|switch) (the |my )?${PCBOT}? ?(it )?(back )?(off|down)\\b`)) return 'stay';
  if (has(q, '\\bwhat (happens|if)\\b.*\\b(miss|forget|skip|dont|do not|late|not on|not home|cant)\\b') && (has(q, `\\b(keep ?-?alives?|start|turn|${PCBOT})\\b`) || !!dayIn(q, '2026-01-01')) && !has(q, '\\b(stop|target|payment|shift|class|call)\\b')) return 'miss';
  if (has(q, `\\b(when|what time|by when|what day|how early)\\b.*\\b(start|turn|switch|put|have|need|needs|be|must)\\b.*\\b${PCBOT}\\b`) && !has(q, '\\b(off|down|stop|update|clean|restart|trade|trading|enter)\\b') || has(q, `\\b(when|what time|by when)\\b.*\\b${PCBOT} (has to|have to|needs? to|must|should|got to) (be )?(on|back|start|running|run)\\b`) || has(q, `\\b(when|what time|by when)\\b.*\\b(does|do|should|must) (the |my )?${PCBOT} (need|have|be|start)\\b`) && !has(q, '\\b(off|trade|trading|enter)\\b')) return 'when';
  if (has(q, `\\b(do i (need|have) to|should i|must i)\\b.*\\b(turn|start|switch|have|put)\\b.*\\b${PCBOT}\\b`) && has(q, '\\b(today|tonight|tomorrow|(this )?weekend|saturday|sunday)\\b') && !has(q, '\\boff\\b')) return 'before';
  return has(q, '\\b(accounts?|evals?|which|who)\\b') && has(q, '\\b(at risk|risk|expires?|close[sd]?|lose|need (a )?trades?|due)\\b') && has(q, `\\b(${WDAYS.join('|')})\\b`) && !accountsIn(q).length ? 'risk' : '';
}
const INTENTS = [
  ['due', (q) => !!dueKind(q)],
  ['hands', (q) => has(q, '\\b(how (do|can|should) i|help me|can you|please|should i|let me|i want to|can i) .*\\b(re-?arm|arm|go live|start the bot|turn (the bot|trading|it) (back )?on|unpause|resume)\\b') || has(q, '^ (please )?(arm|re-?arm|start|unpause|resume) (the |my )?(bots?|atlas|zlarior|trading|accounts?)\\b') || has(q, '\\b(live )?phrase\\b')
    || has(q, '\\b(change|raise|lower|increase|decrease|reduce|double|halve|bump|cut) .*\\b(size|sizing|contracts?|micros?|minis?|risk)\\b') || has(q, '\\b(place|make|take|put on|enter) (a|an|one|the)? ?(trade|order)\\b') && !has(q, '\\b(did|does|will|when|why|which)\\b') || has(q, '^ (please )?(buy|sell|short|long|go long|go short) (\\d+ )?(nq|mnq|now|micros?)\\b')],
  ['buy', (q) => has(q, '\\b(should|can|do) (i|we) .*\\b(buy|get|add|need)\\b.*\\b(eval|evals|account|accounts|50 ?k|25 ?k|rapid)\\b')],
  ['odds', (q) => has(q, '\\b(odds|chances?|probability|likely|likelihood|how sure)\\b') && (accountsIn(q).length > 0 || has(q, '\\b(pass|passes|passing|payouts?|pays?|paid|january|jan|accounts?)\\b'))],
  ['pause', (q) => has(q, '\\b(paused?|on hold)\\b') || has(q, '\\b(is|are|when|why|will|does|do) .*\\b(trading|we trading|we trade|trades?)\\b.*\\b(off|on|back|resumes?|restarts?|starts?|again|stopped)\\b') && !has(q, '\\bwhy (arent|isnt|wont|didnt)\\b') || has(q, '\\bwhen (do|can|will|are) (we|i|the bots?|atlas|zlarior) .*\\b(trade|trading|back|start|resume)\\b') && !has(q, '\\b(next|last|have to|need to|must)\\b')],
  ['keep', (q) => has(q, '\\b(keep ?-?alives?|7 ?-?days?|seven days?|inactiv\\w*)\\b') && !has(q, '\\b(what is|whats|explain) (the|a) (7|seven|inactiv)') || has(q, '\\b(lose|losing|close|closed|safe)\\b.*\\b(holidays?|christmas|new years?|break)\\b') || has(q, '\\b(has|have|need|needs) (to|a) trade\\b.*\\b(next|by|first)\\b')],
  ['danger', (q) => has(q, '\\b(danger|risky|riskiest|weakest|tightest|lowest|least|smallest|worst|closest to (losing|the floor|blowing|dying)|about to (lose|blow)|in trouble|needs? care|careful)\\b') && has(q, '\\b(account|accounts|room|which|one|eval)\\b') || has(q, '\\b(is|are) (my|the)? ?.*\\b(safe|ok|okay|in danger|in trouble|at risk)\\b') && accountsIn(q).length > 0],
  ['next', (q) => has(q, '\\b(next|upcoming|important) (big |important |key )?(dates?|deadlines?|steps?|thing)\\b') || has(q, '\\bwhat (dates?|deadlines?)\\b') || has(q, '\\b(whats|what is) (the )?plan\\b|\\bplan for (january|jan|next week|the week|trading)\\b') || has(q, '\\bwhats next\\b')],
  ['day', (q) => (has(q, '\\b(what do i (do|need|have to)|what should i do|what happens|whats happening|whats on|anything|do i need|what do we do)\\b')) && !!dayIn(q, '2026-01-01') && !has(q, '\\b(news|market)\\b')],
  ['cut', (q) => has(q, '\\bpayouts?\\b') && has(q, '\\b(i|we) (keep|get)\\b|\\bmy (cut|share)\\b|\\bdoes mffu (take|keep)\\b') && !has(q, '\\b(when|how many)\\b')],
  ['claude', (q) => has(q, '\\bclaude\\b') && has(q, '\\b(change|changed|changes|do|did|done|fix|fixed|build|built|work|worked|new)\\b')],
  ['payout', (q) => has(q, '\\b(payouts?|get paid|pays? (me )?out|first money)\\b') && has(q, '\\b(when|next|first|how (far|close|long|soon)|closest)\\b') && !has(q, '\\b(rules?|split|minimum|maximum|max|taxe?s?|after)\\b')],
  ['trades', (q) => has(q, '\\b(did|have|any) .*\\b(trades?|traded)\\b.*\\btoday\\b|\\btrades? today\\b') || has(q, '\\b(todays? (p&l|pnl|profit)|(p&l|pnl) today|(make|made|lose|lost|do|did) .*\\btoday)\\b') && !has(q, '\\b(should|need|have to|to do|what do i)\\b')],
  ['yest', (q) => has(q, '\\byesterday\\b') && has(q, '\\b(we|i|trades?|bots?|p&l|pnl|make|made|how)\\b')],
  ['pc', (q) => has(q, '\\b(is|are) (the |my )?(pc|computer|bots?|zlarior|atlas|rapids?)\\b.*\\b(on|off|running|live|up|awake|trading|working|ok|okay)\\b') || has(q, '\\bhow (are|is) (the |my )?bots?\\b') || has(q, '\\b(bots?|pc) (status|running)\\b')],
  ['today', (q) => has(q, '\\b(what (should|do|can) (i|we) (do|need)|what needs me|needs? (me|my attention)|anything (urgent|i need|to do|for me)|what to do|todays? (plan|priority)|next click)\\b') && !has(q, '\\b(say|focus|month|year|get better|improve|if)\\b')],
  ['decide', (q) => has(q, '\\b(decisions?|decide|waiting (on|for) me|need my yes|yes or no)\\b') && !has(q, '\\b(between|help me|cant decide|whether|if i|how (do|to|can))\\b')],
  ['real', (q) => has(q, '\\b(real money|really made|actually made|made so far|made in total|paid me|been paid|paid out)\\b')],
  ['nq', (q) => has(q, '\\b(whats|what is|where is|wheres|price of) (the )?(nq|nasdaq)( at| price| now| trading)?\\b') && !has(q, '\\b(chart|page|level|levels|high|low)\\b') || has(q, '\\bnq price\\b')],
  ['acct', (q) => (accountsIn(q).length > 0 && has(q, '\\b(balance|room|floor|drawdown|pass|how|at|need|needs|left|status|doing|much|to go)\\b') || has(q, '\\b(my |the |all |each |every )(accounts?|balances?)\\b') || has(q, '\\bhow much (total )?room\\b|\\bhow many accounts\\b|^ (accounts?|balances?|room) $|\\bclosest to (passing|a pass|pass)\\b')) && !has(q, '\\b(rules?|cost|price|fee|contracts|news|limit|week|month|target|p&l|pnl|armed|waiting|called?|name|open|show|trade|trades|tax)\\b')],
];
/** the first intent that fits, or null (instant: no data) */
export function match(q0) { const q = N(q0); if (q.trim().length < 2 || has(q, OTHER)) return null; for (const [id, t] of INTENTS) { try { if (t(q)) return id; } catch (_) { /* next */ } } return null; }

const ALWAYS = { hands: 1, buy: 1, cut: 1, claude: 1, odds: 1, danger: 1, pause: 1 };        // answered with the PC on too; the rest is the live report's then
const LIVE_ONLY = { pc: 1, trades: 1, yest: 1, nq: 1, real: 1 };          // the PC posts but the bot is stopped (no balances): these still belong to the live report, the rest to the files
const LINKS = { mffu: ['renaissance/mffu.html', 'MFFU center'], goals: ['business/goals.html', 'Goals'], bots: ['renaissance/bots.html', 'Bots HQ'], planner: ['renaissance/planner.html', 'Planner'],
  trading: ['renaissance/trading.html', 'Trading'], decide: ['business/plan.html#decide', 'Decisions'], money: ['renaissance/money.html', 'Money'], chart: ['nq/index.html#chartCard', 'NQ chart'] };
const NAME = { zlarior: 'Zlarior 50K', atlas: 'ATLAS funded', fresh25: 'Zlarior 25K #2', rapid1: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' };
const CLOCK_NAME = { rapid2: 'Rapid EOD 25K #2', 'rapid eod 25k #2': 'Rapid EOD 25K #2' };
const LIVE_ID = { zlarior: ['lit', 'mffu50k_eval'], atlas: ['atlas', 'acct_b'], fresh25: ['b25k_2', 'fresh25'], rapid1: ['rapid', 'rapid1'], rapid2: ['rapid2'] };
const ODDS = { zlarior: ['z50_pass', 'pass'], atlas: ['pay1', 'first payout'], fresh25: ['z25_pass', 'pass'], rapid1: ['r25_pass', 'pass'] };
const FIRST = { at: 1350, pays: 250 };                                    // MFFU's minimum first payout on a 25K (CLAUDE.md, owner 2026-11-23)

/** business/goals.json's tested January line of one account -> { good, bad, lostGood, lostBad, by, word } | null */
export function oddsOf(goals, key) {
  const o = ODDS[key], s = o && arr(obj(goals).ladder).find((x) => isObj(x) && x.id === o[0] && x.status !== 'done'); if (!s) return null;
  const m = /about (\d+) in 100[^.]*? by ([A-Z][a-z]{2} \d{1,2})[^.]*?, (\d+) in 100/.exec(String(s.detail)), l = /lost[^:.]*: (\d+) and (\d+) in 100/.exec(String(s.detail));
  return m ? { good: +m[1], by: m[2], bad: +m[3], lostGood: l ? +l[1] : null, lostBad: l ? +l[2] : null, word: o[1] } : null;
}
/** a plan line without a click that is Claude's to give */
const planLine = (w) => { const t = String(w.what || '').trim(); if (!HANDS(t) && !/\.bat\b/i.test(t)) return t; const i = t.indexOf(': '); return `${i > 0 ? t.slice(0, i).replace(/^[A-Z][a-z]+day, /, '') : 'Keep-alive day'}: have the PC on and ask Claude for the next click`; };
const names = (l) => (l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0] || '');
/** WHEN TO START THE BOT (12-26): starting can take up to 32 minutes and the keep-alive trades run 3:33 to 3:48 PM ET, so he reads "by 2:45 PM ET". `cut` = the
 *  plan's own "before 3:15 PM ET", the last moment that can still work: every "is it over" still goes by the cut. date + ms: only on the day itself the words turn
 *  to "now", then to "too late". -> { at, by, full, line, late, over } */
export function botStart(cut, date, ms) {
  const m = /(\d{1,2}):(\d\d) ([AP])M/.exec(String(cut || '')); if (!m) return { at: '', by: '', full: '', line: 'The bot has to be on for it.', late: false, over: false };
  const c = (+m[1] % 12 + (m[3] === 'P' ? 12 : 0)) * 60 + +m[2], a = c - 30, at = `${Math.floor(a / 60) % 12 || 12}:${String(a % 60).padStart(2, '0')} ${a >= 720 ? 'PM' : 'AM'} ET`, last = `${m[0]} ET`;
  let n = -1; if (date && num(ms) != null && etDay(ms) === date) { const h = new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(ms)).split(':'); n = +h[0] * 60 + +h[1]; }
  if (n >= c) return { at, by: `too late now, ${last} was the last moment`, full: `too late now, ${last} was the last moment`, line: `The last moment to start the bot was ${last}.`, late: false, over: true };
  if (n >= a) return { at, by: `now, ${last} is the last moment`, full: `now, ${last} is the last moment that can still work`, line: `Bot not on yet? Start it now: ${last} is the last moment.`, late: true, over: false };
  return { at, by: `by ${at}`, full: `by ${at}; ${last} is the last moment that can still work`, line: `Start the bot by ${at}.`, late: false, over: false };
}
/** one day of W.clock -> "2 accounts need a trade by Mon Dec 28." (the wave's words) */
export const needs = (c) => `${c.names.length} account${c.names.length === 1 ? ' needs' : 's need'} a trade by ${c.day}.`;
const dot = (s) => (/[.!?]$/.test(s) ? s : s + '.');
const planWhy = (w) => sentences(w.why).filter((s) => !HANDS(s) && !/\.bat\b|unarmed/i.test(s)).join(' ');

export function createNow(opts) {
  const o = obj(opts), now = typeof o.now === 'function' ? o.now : () => Date.now(), cache = {};
  const get = typeof o.get === 'function' ? o.get : async (path) => {
    const c = cache[path]; if (c && Date.now() - c.at < 60e3) return c.p;
    const p = (async () => { try { const a = typeof AbortController === 'function' ? new AbortController() : null, tm = a ? setTimeout(() => a.abort(), 6000) : 0; const r = await fetch(SITE + path + '?t=' + Math.floor(Date.now() / 60e3), { cache: 'no-store', signal: a ? a.signal : undefined }); clearTimeout(tm); return r.ok ? await r.json() : null; } catch (_) { return null; } })();
    cache[path] = { at: Date.now(), p }; p.then((v) => { if (!v) delete cache[path]; }); return p;
  };
  // the page's live model (renaissance/ren-live.js), when it is there: the PC's own report beats every file while it is fresh
  let first = null;                                                // one wait for the first report, shared: warming up and his first question do not wait twice
  const live = typeof o.live === 'function' ? o.live : async () => {
    const R = typeof window !== 'undefined' ? window.REN : null; if (!R) return null;
    if (!(R.last && R.last.m)) await (first = first || new Promise((ok) => { try { addEventListener('ren:data', ok, { once: true }); } catch (_) { /* */ } setTimeout(ok, 2500); }));
    return R.last && R.last.m ? R.last.m : null;
  };
  const storage = () => { try { return o.storage || (typeof localStorage !== 'undefined' ? localStorage : null); } catch (_) { return null; } };

  async function world() {
    const [b, g, d, off, news, wr, m] = await Promise.all([get('board/board.json'), get('business/goals.json'), get('business/decisions.json'), get('pc_off.json'), get('nq/news_week.json'), get('nq/week_review.json'), Promise.resolve().then(live).catch(() => null)]);
    const t = now(), today = etDay(t), M = obj(m), pc = obj(M.pc), W = { t, today, events: arr(obj(b).events).filter((e) => isObj(e) && num(e.t) != null).sort((x, y) => y.t - x.t), goals: obj(g), todo: arr(obj(d).todo), dec: d ? askTodos(d, today).concat(arr(obj(d).items)) : null, off: arr(obj(off).days).map(String), news: news ? arr(obj(news).events).filter(isObj) : null, m: M };
    W.fresh = !!M.has && num(pc.age) != null && pc.age < 2 * 3600 && pc.state !== 'down';
    W.rows = arr(obj(b).accounts).filter((a) => isObj(a) && NAME[a.key] && num(a.balance) != null).map((a) => {
      const big = /50K/.test(a.plan), start = big ? 50000 : 25000, funded = a.stage === 'funded';
      const r = { key: a.key, name: NAME[a.key], funded, max: big ? 2000 : 1000, bal: funded && a.balance > 20000 ? a.balance - start : a.balance, room: num(a.room), floor: num(a.floor), go: num(a.to_pass), t: num(a.src_t), live: false };
      const L = W.fresh ? arr(M.accounts).find((x) => isObj(x) && LIVE_ID[a.key].includes(x.id)) : null;
      if (L && num(L.balance) != null) Object.assign(r, { bal: L.balance, go: num(L.toGo) != null ? L.toGo : r.go, room: num(L.room), ...(L.src === 'PC last report' ? { t: num(L.srcT) || r.t } : { t: num(pc.heardT) || r.t, live: true }) });   // 12-25: a stopped bot's post carries no balances: those are the LAST report's, never 'live'
      if (r.funded) r.go = Math.max(0, FIRST.at - r.bal);
      return r;
    }).sort((x, y) => Object.keys(NAME).indexOf(x.key) - Object.keys(NAME).indexOf(y.key));
    W.acct = W.fresh && W.rows.some((r) => r.live);                       // the balances themselves are the PC's own, now
    W.t0 = Math.max(0, ...W.rows.map((r) => r.t || 0)) || null; W.heard = Math.max(W.t0 || 0, num(pc.heardT) || 0) || null;   // t0 = the day of the account numbers, heard = the PC's last sign of life: a stopped bot reports without balances
    W.week = arr(W.goals.week).filter((x) => isObj(x) && /^\d{4}-\d\d-\d\d$/.test(x.date) && x.date >= today).sort((x, y) => x.date.localeCompare(y.date));
    W.isOff = W.off.includes(today);
    /* 12-25: the 7-day clocks, by the day they run out ("5 accounts by Mon Dec 28" was every running clock; 2 are due that day). Source: the week
       file's clock[].hard; without it, the plan's own "Last day <date>: <accounts>" words. [{ date, day, names }] soonest first */
    const by = {}, wk = arr(obj(wr).weeks).find((x) => isObj(x) && arr(x.clock).length), late = (x) => String(x.last_fill || '') > today;
    // 12-30: trades by hand on a day the PC was silent are in the plan (a keep-alive line marked done), not yet in the week file: from that day a new 7 days run
    const hand = arr(W.goals.week).filter((x) => isObj(x) && x.status === 'done' && /7 days without a trade|keep-alive/i.test(`${x.what} ${x.why}`) && /^\d{4}-\d\d-\d\d$/.test(x.date) && x.date <= today).map((x) => x.date).sort().pop() || '', lastDay = (c) => (hand && String(c.last_fill || '') < hand ? addDays(hand, 7) : String(c.hard));
    for (const c0 of wk ? wk.clock : []) { const c = isObj(c0) ? { ...c0, hard: lastDay(c0) } : null; if (c && /^\d{4}-\d\d-\d\d$/.test(c.hard) && c.hard >= today && !late(c)) (by[c.hard] = by[c.hard] || []).push(CLOCK_NAME[String(c.name).toLowerCase()] || String(c.name)); }
    W.clock = Object.keys(by).sort().map((x) => ({ date: x, day: dayName(x), names: by[x] }));
    if (!W.clock.length) W.clock = lastDays(W).map((x) => ({ day: x.day, date: dateOf(x.day, today), names: x.who.split(/, | and /).filter(Boolean) })).filter((x) => x.date);
    let back = today; while (W.off.includes(back)) back = addDays(back, 1); W.back = back;
    const lp = obj(obj(M.ops).armed).paused, hold = String(obj(W.goals.hold).until || ''), endLine = arr(W.goals.week).find((x) => /pause ends/i.test(String(obj(x).why)));
    W.pause = W.fresh ? (lp ? { live: true, label: String(lp) } : null) : (hold || endLine) ? { live: false, until: hold || endLine.date, label: dayName(hold || endLine.date), more: endLine ? sentences(endLine.why).filter((s) => !/pause ends/i.test(s) && !HANDS(s)).join(' ') : '' } : null;
    W.paused = !!W.pause && (W.pause.live || today < W.pause.until);
    return W;
  }
  const asOf = (W) => (W.t0 ? `${dayName(etDay(W.t0 * 1000))}, ${clock(W.t0 * 1000)} ET` : '');
  const from = { acct: (W) => (W.acct ? 'The PC, live' : `The PC's last report, ${asOf(W)}`), goals: (W) => `Goals page, ${dayName(String(W.goals.updated || '').slice(0, 10))}` };
  const line = (r) => `${r.name}: ${usd(r.bal, r.funded)}, ${usd(r.go)} ${r.funded ? 'to the first payout' : 'to pass'}${r.room != null ? `, ${usd(r.room)} room` : ''}`;
  const reply = (id, text, src, links, say) => ({ text, say: say || text.replace(/\n+/g, ' '), from: src, intent: 'n_' + id, links: arr(links).map((k) => LINKS[k]).filter(Boolean).map((l) => ({ href: SITE + l[0], label: l[1] })) });
  const pauseShort = (W) => (W.paused ? `Trading is paused until ${W.pause.label}.` : '');
  const offShort = (W) => { const last = addDays(W.back, -1), who = W.fresh ? 'The bots' : 'The PC and the bots'; return last === W.today ? `${who} are off today by your choice.` : `${who} are off by your choice through ${dayName(last)}.`; };
  const lastDays = (W) => { const out = []; W.week.forEach((w) => { const rx = /Last day ([A-Z][a-z]{2} [A-Z][a-z]{2} \d{1,2}): ([^.]+)\./g; let m; while ((m = rx.exec(String(w.why)))) out.push({ day: m[1], who: m[2].trim() });
    if (w.status !== 'done' && (m = /last day for all \d+ accounts is ([A-Z][a-z]{2} [A-Z][a-z]{2} \d{1,2})\b/.exec(String(w.why)))) out.push({ day: m[1], who: W.rows.map((r) => r.name).join(', ') }); }); return out; };
  const openDec = (W) => arr(W.dec).filter((x) => isObj(x) && x.status === 'open');
  const oddsLine = (W, k) => { const x = oddsOf(W.goals, k); return x ? `${NAME[k]}, ${x.word} by ${x.by}: ${x.good} in 100 in a market like 2026, ${x.bad} in 100 in one like 2021-25${x.lostGood != null ? `. ${k === 'atlas' ? 'Lost first' : 'Lost or too low to trade first'}: ${x.lostGood} and ${x.lostBad} in 100` : ''}.` : ''; };
  const own = (r, l) => (l.length ? { ...r, private: true } : r);                 // his own planner words are in it: stays on this phone, never on the wall
  const tasksOn = (d) => { try { const l = JSON.parse((storage() && storage().getItem('ren.planner.tasks')) || '[]'); return arr(l).filter((x) => isObj(x) && x.text && !x.done && x.due === d).map((x) => String(x.text).slice(0, 80)); } catch (_) { return []; } };
  const tasksToday = (W) => { try { const l = JSON.parse((storage() && storage().getItem('ren.planner.tasks')) || '[]'); return arr(l).filter((x) => isObj(x) && x.text && !x.done && x.due && x.due <= W.today).map((x) => String(x.text).slice(0, 80)); } catch (_) { return []; } };
  const EST = 'An estimate from 1,000 test runs, not a promise.';

  const A = {
    hands: (W) => reply('hands', `${CLICK}\nI never arm a bot, change a size or place a trade, and I do not walk you through it.${W.paused ? ` ${pauseShort(W)}` : ''}`, W.pause ? from.goals(W) : 'My own rules', ['bots']),
    buy: (W) => { const r = sentences(W.goals.bad_case).find((s) => /no new eval/i.test(s)); if (!r) return null;
      return reply('buy', `Not now.\n${r}${W.paused ? ` ${pauseShort(W)}` : ''}${W.rows.length ? ` You have ${W.rows.length} accounts.` : ''}`, from.goals(W), ['goals', 'mffu']); },
    odds: (W, q) => { let ks = accountsIn(q); if (!ks.length) ks = has(N(q), '\\bpayouts?|pays?|paid\\b') ? ['atlas'] : Object.keys(NAME); const ls = ks.map((k) => oddsLine(W, k)).filter(Boolean), miss = ks.filter((k) => !oddsOf(W.goals, k));
      if (!ls.length && !arr(W.goals.ladder).length) return null;
      return reply('odds', ls.concat(miss.length ? [`${miss.map((k) => NAME[k]).join(' and ')}: no tested number on file.`] : []).join('\n') + (ls.length ? `\n${W.pause ? 'That is for a January with ATLAS on all month; it is off now.' : 'With ATLAS on all month.'} ${EST}` : ''), from.goals(W), ['goals', 'mffu']); },
    pause: (W) => { if (!W.pause) return null; if (W.pause.live) return reply('pause', `Yes, trading is paused until ${W.pause.label}.\nNo new trades on any account; only the 1-contract keep-alive runs.`, from.acct(W), ['bots', 'trading']);
      if (!W.paused) return reply('pause', `The pause was set to end ${W.pause.label}.\nI have no newer word from the PC, so I cannot say what is on now. ${CLICK}`, from.goals(W), ['bots']);
      return reply('pause', `Trading is paused until ${W.pause.label}.\nNo new trades on any account; only the 1-contract keep-alive runs, so MFFU keeps the accounts open.${W.pause.more ? ' ' + W.pause.more : ''}`, from.goals(W), ['goals', 'bots']); },
    keep: (W, q) => { const w = W.week.find((x) => x.status !== 'done' && /keep-alive|7 days/i.test(`${x.what} ${x.why}`)); if (!w) return null; const d = W.clock.length ? W.clock.map((x) => ({ day: x.day, who: names(x.names) })) : lastDays(W), next = W.week.find((x) => x.date > w.date && /keep-alive/i.test(x.why));
      const wh = /\bat (\d{1,2}:\d\d [AP]M ET)/.exec(next ? next.why : '');
      const c = W.clock[0], cut = (/\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(w.what) || [])[1];
      return reply('keep', `${c && c.date === w.date ? `${needs(c)}\n${botStart(cut, w.date, W.t).line} ${CLICK}` : `${dayName(w.date)}: ${planLine(w).replace(/^[a-z]/, (x) => x.toUpperCase())}.`}\n${d.length ? 'Last day before MFFU can close an account:\n' + d.map((x) => `${x.day}: ${x.who}`).join('\n') : 'MFFU can close an account after 7 days without a trade.'}${next ? `\nThe one after: ${dayName(next.date)}${wh ? ', ' + wh[1] : ''}, by the bot itself if the PC is on.` : ''}`, from.goals(W), ['goals', 'mffu']); },
    due: (W, q) => { const k = dueKind(q), c = W.clock.filter((x) => x.date && x.date >= W.today); if (!c.length || !k) return null; const w = W.week.find((x) => x.date === c[0].date && !x.auto), cut = w && (/\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(w.what) || [])[1], B = botStart(cut, c[0].date, W.t), by = `${c[0].day}${cut ? `, ${B.full}` : ''}`;
      const who = `${needs(c[0]).replace(/\.$/, '')}: ${names(c[0].names)}.`, then = c[1] ? `Last day ${c[1].day}: ${names(c[1].names)}.` : '', st = W.week.find((x) => /\bleave the pc\b/i.test(x.what)), stay = st ? `${dot(st.what)}` : '', src = from.goals(W), ln = ['goals', 'mffu'];
      if (k === 'stay') return st ? reply('due', `${stay}\n${planWhy(st)}`, src, ln) : null;
      if (k === 'miss') { const f = W.rows.find((x) => x.funded && c[0].names.some((n) => /atlas/i.test(n))); return reply('due', `MFFU can close ${names(c[0].names)}.\nThey allow 7 days without a trade, and ${c[0].day} is the last one for ${c[0].names.length === 1 ? 'it' : 'them'}.${f ? ` ATLAS is your funded one (${usd(f.bal, true)}).` : ''}${then ? '\n' + then : ''}\nSo have the bot on: ${by}.`, src, ln); }
      if (k === 'risk') return reply('due', `${who}\n${then ? then + '\n' : ''}MFFU can close an account after 7 days without a trade. The bot places it if it is on.${cut ? ` ${B.line}` : ''}`, src, ln);
      return reply('due', `${k === 'before' && c[0].date > W.today ? `No, not before ${c[0].day}.\nThen have the PC and bot on${cut ? ` ${B.full}` : ''}` : by}.\n${who}${then ? ' ' + then : ''}${stay ? '\n' + stay : ''}\n${CLICK}`, src, ln); },
    danger: (W, q) => { const ks = accountsIn(q), rs = W.rows.filter((r) => r.room != null && (!ks.length || ks.includes(r.key))).sort((x, y) => x.room / x.max - y.room / y.max); if (!rs.length) return null; const r = rs[0];
      const head = rs.length > 1 ? `${r.name} is the tightest: ${usd(r.room)} of its ${usd(r.max)} room left.` : `${r.name} has ${usd(r.room)} of its ${usd(r.max)} room left${r.room / r.max < 0.35 ? ': tight' : r.room / r.max < 0.6 ? ': about half' : ''}.`;
      return reply('danger', `${head}${rs.length > 1 ? '\nThen ' + rs.slice(1).map((x) => `${x.name} ${usd(x.room)} of ${usd(x.max)}`).join(', ') + '.' : ''}${W.paused ? `\n${pauseShort(W)} Only the keep-alive trades (1 micro) run until then.` : ''}`, from.acct(W), ['mffu']); },
    next: (W) => { const ls = W.week.filter((w) => w.date > W.today || !w.auto); if (!ls.length) return null; const ev = arr(W.news).filter((e) => e.date >= W.today).slice(0, 1).map((e) => ({ date: e.date, t: `${e.title}, ${hm12(e.time)} ET` }));
      const all = ls.map((w) => ({ date: w.date, t: planLine(w) })).concat(ev).sort((x, y) => x.date.localeCompare(y.date));
      return reply('next', all.slice(0, 5).map((x) => `${dayName(x.date)}: ${x.t}`).join('\n'), from.goals(W), ['goals', 'planner']); },
    day: (W, q) => { const d = dayIn(q, W.today), ws = W.week.filter((x) => x.date === d), ev = arr(W.news).filter((e) => e.date === d), tk = tasksOn(d);
      if (!ws.length) {                                                          // a day with nothing on the plan: say so and name the next one, never "I cannot see your Planner"
        const nx = W.week.find((x) => x.date > d && !x.auto) || W.week.find((x) => x.date > d); if (d !== addDays(W.today, 1) || !nx) return null;
        return own(reply('day', `${dayName(d)}: ${tk.length ? 'in your planner: ' + tk.slice(0, 3).join('; ') : 'nothing is waiting for you'}.${ev.map((e) => ` News: ${e.title}, ${hm12(e.time)} ET.`).join('')}\nNext: ${dayName(nx.date)}, ${dot(planLine(nx))}`, from.goals(W), ['goals', 'planner']), tk); }
      return reply('day', ws.map((w) => `${dayName(d)}: ${dot(planLine(w))}${planWhy(w) ? '\n' + planWhy(w) : ''}`).join('\n') + ev.map((e) => `\nNews: ${e.title}, ${hm12(e.time)} ET.`).join(''), from.goals(W), ['goals', 'planner']); },
    payout: (W, q) => { const r = W.rows.find((x) => x.key === 'atlas'); if (!r) return null; const x = oddsOf(W.goals, 'atlas');
      return reply('payout', `ATLAS is ${usd(r.go)} from its first payout.\nIt shows ${usd(r.bal, true)}; MFFU pays ${usd(FIRST.pays)} at ${usd(FIRST.at)}.${W.paused ? ` No date yet: ${pauseShort(W).replace(/^T/, 't')}` : ''}${x ? ` ${W.paused ? `With ATLAS on all January the chance by ${x.by} would be` : `Chance by ${x.by}:`} ${x.good} in 100 in a market like 2026, ${x.bad} in one like 2021-25.` : ''}`, from.acct(W), ['mffu', 'goals']); },
    cut: async (W) => { const rl = arr(obj(await get('business/accounts.json')).rules).filter(Array.isArray), pct = (n) => { const x = rl.find((r) => r[0] === n), m = x && /keep (\d+)%/.exec(String(x[1])); return m ? +m[1] : null; }, b = pct('Builder 50K'), r = pct('Rapid EOD 25K'); if (b == null) return null;
      return reply('cut', `You keep ${b}% on the Builder plans (ATLAS)${r != null ? ` and ${r}% on the Rapids` : ''}.\nATLAS's first ${usd(FIRST.pays)} is ${usd(FIRST.pays * b / 100)} to you; ${usd(FIRST.pays * b / 100 * 0.3)} of that goes to the tax pot (30%).`, 'MFFU rules on file', ['mffu', 'money']); },
    claude: (W) => { const ev = W.events.filter((e) => e.kind === 'claude_note').slice(0, 3); if (!ev.length) return null;
      return reply('claude', `Claude's newest notes on the Board:\n${ev.map((e) => `${dayName(etDay(e.t * 1000))}: ${sentences(String(e.text).replace(/^[\d-]+ ~?[\d:]+ ET: /, ''))[0]}`).join('\n')}`, `The Board, ${dayName(etDay(ev[0].t * 1000))}`, ['bots']); },
    trades: (W) => (W.isOff ? reply('trades', `No trades today.\n${offShort(W)} ${pauseShort(W)}`.trim(), 'Planned PC-off days', ['trading']) : null),
    yest: (W) => { const y = addDays(W.today, -1); return W.rows.length ? reply('yest', `I have no day total for yesterday (${dayName(y)}).\n${W.off.includes(y) ? 'The PC was on your planned-off list. ' : ''}The last numbers it sent are from ${asOf(W)}.`, from.acct(W), ['mffu'], `I have no day total for yesterday. The last numbers are from ${asOf(W)}.`) : null; },
    pc: (W) => (W.isOff ? reply('pc', `Off, by your choice.\n${offShort(W)} Planned back ${dayName(W.back)}. ${pauseShort(W)}`.trim(), 'Planned PC-off days' + (W.t0 ? ` · last report ${asOf(W)}` : ''), ['bots']) : null),
    today: (W) => { if (!W.isOff && !W.paused) return null; const d = openDec(W), n = W.week.find((w) => w.date > W.today && !w.auto) || W.week.find((w) => w.date > W.today), mine = W.week.filter((w) => w.date === W.today && !w.auto), tk = tasksToday(W), ls = [];
      if (mine.length) ls.push(...mine.map((w) => `Today: ${dot(planLine(w))}`)); else ls.push('Nothing for the bots today.');
      ls.push(`${W.isOff ? offShort(W) + ' ' : ''}${pauseShort(W)}`.trim());
      if (tk.length) ls.push(`Planner: ${tk.slice(0, 3).join('; ')}${tk.length > 3 ? ` and ${tk.length - 3} more` : ''}.`);
      if (d.length) ls.push(`${d.length === 1 ? 'One decision is' : d.length + ' decisions are'} waiting: ${String(d[0].question).replace(/\s*\([^)]*\)/g, '')}`);
      if (n) ls.push(`Next: ${dayName(n.date)}, ${dot(planLine(n))}`);
      return own(reply('today', ls.join('\n'), from.goals(W), ['decide', 'planner'].slice(d.length ? 0 : 1)), tk); },
    decide: (W, q) => { if (!W.dec) return null; const d = openDec(W);
      if (/\bwaiting (on|for) me\b/i.test(String(q || '')) && !/decision|decide|yes/i.test(q)) {       // the ONE to-do list, as Home shows it (12-28: it named one question and left the PC out)
        const T = arr(W.todo).filter((x) => isObj(x) && x.what && !(x.until && String(x.until) < W.today)).slice(0, 5);
        if (T.length) return reply('decide', `${T.length === 1 ? 'One thing waits' : T.length + ' things wait'} on you:\n${T.map((x) => `${String(x.what)}${/\?$/.test(x.what) ? '' : x.by ? `, ${x.by}` : ''}${/\?$/.test(x.what) ? '' : '.'}`).join('\n')}`, 'Your to-do list', ['decide']); } if (!d.length) return reply('decide', 'No decision is waiting on you.', 'Decisions', ['decide']);
      const x = d[0]; return reply('decide', `${d.length === 1 ? 'One decision' : d.length + ' decisions'}: ${x.question}\n${x.tell ? `${/\d/.test(x.by || '') ? `Tell Claude by ${String(x.by).replace(/^by /i, '')}.` : 'Tell Claude.'}${x.why ? ' ' + x.why : ''}${d[1] ? `\nAlso: ${d[1].question}` : ''}` : `${x.recommend_why ? x.recommend_why + ' ' : ''}Tap yes, no or later on the card.`}`, `Decisions, ${dayName(String(x.updated || x.added || '').slice(0, 10))}`, ['decide']); },
    real: async (W) => { const T = num(obj(obj(await get('money/truth.json')).realized).total), m = T != null ? [0, usd(T), String(W.today).slice(0, 4)] : /trading paid (\$[\d,]+) in (\d{4})/i.exec(JSON.stringify(arr(W.goals.rules))); if (!m) return null; const r = W.rows.find((x) => x.key === 'atlas');
      return reply('real', `Trading has paid you ${m[1]} in ${m[2]}.\n${r ? `ATLAS's ${usd(r.bal, true)} is not money until MFFU pays it out.` : 'Account profit is not money until MFFU pays it out.'}`, from.goals(W), ['money']); },
    nq: async (W) => { const b = obj(await get('nq/brief.json')), p = num(obj(b.market).last), to = String(obj(b.data).bars_to || ''); if (p == null || !to) return null;
      return reply('nq', `NQ was last at ${p.toLocaleString('en-US', { minimumFractionDigits: 2 })}.\nThat is the last price in my files (${dayName(to.slice(0, 10))}, ${hm12(to.slice(11, 16))} ET), not a live one.`, 'NQ brief, futures bars', ['chart']); },
    acct: (W, q) => { const ks = accountsIn(q), rs = ks.length ? W.rows.filter((r) => ks.includes(r.key)) : W.rows, n = N(q); if (!rs.length) return null;
      if (has(n, '\\bclosest to (passing|a pass|pass)\\b')) { const e = W.rows.filter((r) => !r.funded && r.go != null).sort((x, y) => x.go / x.max - y.go / y.max)[0]; if (e) return reply('acct', `${e.name}: ${usd(e.go)} to pass.\nIt is at ${usd(e.bal)}${e.room != null ? ` with ${usd(e.room)} room` : ''}.`, from.acct(W), ['mffu']); }
      if (rs.length === 1) { const r = rs[0], big = r.funded ? FIRST.at : null;
        if (has(n, '\\b(room|floor|drawdown|left)\\b')) return reply('acct', `${r.name} has ${usd(r.room)} of room.\nIt is at ${usd(r.bal, r.funded)}. Max loss on this plan: ${usd(r.max)}.`, from.acct(W), ['mffu']);
        if (has(n, '\\b(pass|need|needs|to go)\\b') || r.funded) return reply('acct', r.funded ? `${r.name} is at ${usd(r.bal, true)}.\n${usd(r.go)} to its first payout (${usd(FIRST.pays)} at ${usd(big)}), ${usd(r.room)} room.` : `${r.name} needs ${usd(r.go)} to pass.\nIt is at ${usd(r.bal)} with ${usd(r.room)} room.`, from.acct(W), ['mffu']);
        return reply('acct', `${r.name} is at ${usd(r.bal)}.\n${usd(r.go)} to pass, ${usd(r.room)} room.`, from.acct(W), ['mffu']); }
      const low = rs.filter((r) => r.room != null && r.max).sort((x, y) => x.room / x.max - y.room / y.max)[0]; return reply('acct', `${ks.length ? '' : `${low ? `The tight one is ${low.name}: ${usd(low.room)} of room.\n` : ''}${rs.length} accounts: ${rs.filter((r) => r.funded).length} funded, ${rs.filter((r) => !r.funded).length} evals.\n`}${rs.map(line).join('\n')}`, from.acct(W), ['mffu']); },
  };
  async function ask(q) {
    const id = match(q); if (!id) return null;
    const W = await world(); if (W.fresh && !ALWAYS[id] && (W.acct || LIVE_ONLY[id])) return null;
    const r = await A[id](W, q); if (r) { r.text = safe(r.text); r.say = safe(r.say); } return r;
  }
  /** what he most likely wants now, while the PC is off or trading is paused ([] = the live chips) */
  async function chips() { const W = await world(); return W.acct || !(W.isOff || W.paused) ? [] : ['What should I do today?', 'How are my accounts?', 'When does trading come back?', 'What are the payout odds?']; }
  async function brief() { const W = await world(); if (W.acct || !(W.isOff || W.paused)) return null; const a = A.today(W), r = W.rows.slice().filter((x) => x.room != null).sort((x, y) => x.room / x.max - y.room / y.max)[0], p = W.rows.find((x) => x.key === 'atlas'); if (!a) return null;
    const e = arr(W.news).find((x) => x.date >= W.today), t = [a.text, p ? `ATLAS: ${usd(p.go)} to its first payout.` : '', r ? `Tightest account: ${r.name}, ${usd(r.room)} room.` : '', e ? `Next big news: ${e.title}, ${dayName(e.date)}, ${hm12(e.time)} ET.` : ''].filter(Boolean).join('\n');
    return Object.assign(a, { text: safe(t), say: safe(t.replace(/\n+/g, ' ')), intent: 'n_brief', from: a.from + (W.t0 ? ` · the PC's last report, ${asOf(W)}` : '') }); }
  /** the same truth as rows, for the Night report and the Glance page (they draw it; the words are these) */
  async function night() {
    const W = await world(), x = openDec(W)[0], ev = arr(W.news).filter((e) => e.date >= W.today).slice(0, 1).map((e) => ({ date: e.date, t: `${e.title}, ${hm12(e.time)} ET`, why: 'Big US news. Prices can jump.' }));
    const dates = W.week.filter((w) => w.date > W.today).map((w) => ({ date: w.date, t: planLine(w), why: planWhy(w) })).concat(ev).sort((a, b) => a.date.localeCompare(b.date)).slice(0, 5);
    return { today: dayName(W.today), fresh: W.acct, off: W.isOff, paused: W.paused, asOf: asOf(W), goalsOf: W.goals.updated ? from.goals(W) : '', offText: W.isOff ? offShort(W) : '', pauseText: pauseShort(W),
      rows: W.rows.map((r) => ({ name: r.name, funded: r.funded, bal: usd(r.bal, r.funded), balance: r.bal, go: r.go, goText: `${usd(r.go)} ${r.funded ? 'to the first payout' : 'to pass'}`, room: r.room, roomText: r.room != null ? usd(r.room) : '', max: r.max, frac: r.room != null ? Math.max(0, Math.min(1, r.room / r.max)) : null, t: r.t })),
      dates: dates.map((d) => ({ day: dayName(d.date), t: safe(d.t).replace(/^[a-z]/, (c) => c.toUpperCase()), why: safe(d.why) })),
      dec: x ? { q: safe(x.question), why: safe(x.recommend_why || x.why || ''), n: openDec(W).length } : null, decKnown: !!W.dec,
      notes: W.events.filter((e) => e.kind === 'claude_note').slice(0, 3).map((e) => ({ day: dayName(etDay(e.t * 1000)), t: safe(sentences(String(e.text).replace(/^[\d-]+ ~?[\d:]+ ET: /, ''))[0] || '') })) };
  }
  return { match, ask, chips, brief, night, world, get };
}
export default createNow;
