// THE COACH (wave 12-26, lane j-coach): JARVIS as trading teacher and analyst. One lesson a day (3 minutes), a quiz that comes back when a card is due
// (spaced repetition), and plain explanations of any trade, day, level or tested idea. No key needed.
//   createCoachPack(opts) -> { id: 'coach', defs, pick(text), run(name, args), match(text) -> bool, ask(text) -> reply | null, api }
//     opts = what makePacks (chain.js) gives every pack: { getJSON?, now?, storage?, site? }   (tests pass getJSON / now / storage)
//   reply = { text, say, from, links, follow, visual?, intent: 'coach_<what>', private? }      (docs/JARVIS_FULL.md)
//   match() is strict: only the coach's own questions, or an answer while his quiz is open. Any clearly different question pauses the quiz (it is
//   never swallowed); "continue the quiz" or a plain letter picks it up again.
// Hard lines: he teaches and explains, never suggests a trade, a size or arming. Every moving number is read from a file of this site with its date;
// a backtest is called a backtest. His answers and progress live only in this phone's localStorage (KEY) and never go to an AI (private: true).
// Read only, no outside host, no DOM (coach/index.html is the page). ES2020, no regex lookbehind. Test: tests/test_w26_j-coach.mjs.
import { LESSONS, TRACKS } from './lessons.js?v=1';

export const KEY = 'jarvis.coach.v1';
export const STEPS = [1, 2, 5, 12, 30, 60];                                   // days until a card comes back, by how often in a row he knew it
const HIDDEN = new RegExp('bl' + 'itz', 'i');
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), obj = (x) => (isObj(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const BASE = (() => { try { return new URL('../../', import.meta.url).href; } catch (_) { return '/'; } })();
const YMD = /^\d{4}-\d\d-\d\d$/;

/* ------------------------------------------------------------------------------------------------ words for numbers and days */
const usd = (v, cents) => { const n = num(v); if (n == null) return '-'; const a = Math.abs(n), s = cents && a % 1 >= 0.005 ? a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : Math.round(a).toLocaleString('en-US'); return (n < 0 && s !== '0' ? '-' : '') + '$' + s; };
const usdS = (v, c) => (num(v) > 0 ? '+' : '') + usd(v, c);
const px = (v) => (num(v) == null ? '-' : v.toLocaleString('en-US', { maximumFractionDigits: 2 }));
const pts = (v) => (Math.round(v * 4) / 4).toLocaleString('en-US');
const plural = (n, w) => `${n.toLocaleString('en-US')} ${w}${n === 1 ? '' : 's'}`;
const pct = (v) => Math.round(v * 100) + '%';
const hm12 = (s) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };
const hmOf = (sec) => new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(sec * 1000));
const dayFmt = (d, o) => new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', ...o }).replace(',', '');
const plus = (d, n) => new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
const etDay = (ms) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(ms));
const clean = (s, n) => { const t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(), k = n || 300; return t.length > k ? t.slice(0, k - 1).replace(/\s+\S*$/, '') + '…' : t; };
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const low = (s) => (/^([A-Z]{2,}|[A-Z][ ,]|[A-Z]\d|0)/.test(s) ? s : s[0].toLowerCase() + s.slice(1));

/* ------------------------------------------------------------------------------------------------ what he asked */
export const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’‘`]/g, "'").replace(/\b(what|who|how|where|that|it|here)'?s\b/g, '$1 is').replace(/\b(lit|atlas|zlarior)(?:'s|s')(?= )/g, '$1').replace(/'/g, '').replace(/(\d),(\d{3})/g, '$1$2').replace(/[^a-z0-9$%&#./+-]+/g, ' ').replace(/[.]+(\s|$)/g, ' ').replace(/\s+/g, ' ').trim().replace(/^((hey |ok |okay |so |yo |please |pls |jarvis |can you |could you |would you |will you |i want you to |and )+)/, '') + ' ';
const CHANGE = / (remind me|remember|add|create|delete|remove|schedule|save|send|email|call|arm|re-?arm|buy|sell|go long|go short|close out|flip|put me|take a trade|change|raise|lower|increase|decrease|turn (on|off)|open|search|google|page) /;
const NAMES = new Map(); LESSONS.forEach((l) => [l.id.length > 2 ? l.id : null, l.t.toLowerCase(), ...l.say].filter(Boolean).forEach((s) => { [N(s).trim(), N(s).trim().replace(/^(the|a|an) /, '')].forEach((k) => { if (!NAMES.has(k)) NAMES.set(k, l.id); }); }));
export const byId = Object.fromEntries(LESSONS.map((l) => [l.id, l]));
NAMES.set('r', 'r'); NAMES.set('nq', 'nq'); NAMES.set('gamma', 'gamma'); NAMES.set('stops', 'stop');
/** a short phrase -> the lesson it names, or null (the whole phrase must be the name: "vwap", "the vix", "order blocks") */
export function lessonOf(s) {
  let q = N(s).trim().replace(/^(about |on |of |the |a |an |our |my |your |some )+/, '');
  for (let i = 0, a = ''; i < 4 && a !== q; i++) { a = q; q = q.replace(/ (mean|means|works?|exactly|again|in trading|in plain words|in simple words|in plain english|please|actually|simply|for me|thing|stuff|concept|idea|to me|like im (5|five)|trading|right)$/, '').trim(); }
  if (!q || q.split(' ').length > 6) return null;
  for (const k of [q, q.replace(/s$/, ''), q.replace(/^dealer /, ''), q.replace(/ (level|rule|report|index|indicator|strategy|candle|order)s?$/, '')]) if (NAMES.has(k)) return byId[NAMES.get(k)];
  return null;
}
const WD = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MO = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
/** the past day a question names: "monday" = the last one, "dec 21", "12/21", "yesterday", "october 28 2025" -> 'YYYY-MM-DD' | '' */
export function pastDay(q0, today) {
  const q = N(q0); let m;
  if (/ yesterday /.test(q)) return plus(today, -1);
  if (/ today /.test(q)) return today;
  if ((m = / (\d{4}-\d\d-\d\d) /.exec(q))) return m[1];
  const md = (a, b, y) => { const d = `${String(a).padStart(2, '0')}-${String(b).padStart(2, '0')}`; if (+a < 1 || +a > 12 || +b < 1 || +b > 31) return ''; return y ? `${y}-${d}` : `${d > today.slice(5) ? +today.slice(0, 4) - 1 : today.slice(0, 4)}-${d}`; };
  if ((m = new RegExp(` (${MO.join('|')})[a-z]* (?:the )?(\\d{1,2})(?:st|nd|rd|th)?(?: (20\\d\\d))? `).exec(q))) return md(MO.indexOf(m[1]) + 1, m[2], m[3]);
  if ((m = / (\d{1,2})[/-](\d{1,2})(?:[/-](20\d\d))? /.exec(q))) return md(m[1], m[2], m[3]);
  if ((m = new RegExp(` (last )?(${WD.join('|')}|mon|tue|tues|wed|thu|thur|thurs|fri)s? (the (\\d{1,2})(st|nd|rd|th)? )?`).exec(q))) {
    const w = WD.findIndex((x) => x.startsWith(m[2].slice(0, 3))); let n = (new Date(today + 'T12:00:00Z').getUTCDay() - w + 7) % 7; if (!n) n = 7;
    if (m[4]) { for (let i = 0; i < 60; i++) { const d = plus(today, -i); if (+d.slice(8) === +m[4]) return d; } }
    return plus(today, -n);
  }
  return '';
}
const botOf = (n) => (/ atlas /.test(n) ? 'ATLAS' : / (lit|zlarior) /.test(n) ? 'LIT' : '');
const DAYW = `(?:yesterday|today|(?:last )?(?:${WD.join('|')})|(?:${MO.join('|')})[a-z]* (?:the )?\\d{1,2}(?:st|nd|rd|th)?(?: 20\\d\\d)?|\\d{1,2}/\\d{1,2}(?:/20\\d\\d)?|\\d{4}-\\d\\d-\\d\\d)`;
const RX = {
  stop: /^ (stop|end|quit|cancel|exit|leave|finish|close|no more)( the| this| my)? ?(quiz|lesson|test|questions?)? $|^ (i )?(want to|wanna|lets|let us|can we) stop( now| here| the quiz)? $|^ (enough|thats enough|that is enough|not now|later|im tired) $|^ (im|i am) done( with (the|this) quiz)? $/,
  cont: /^ (continue|resume|carry on|go on|back to|keep going|finish)( with)?( the| my| our)? ?(quiz|test)? $|^ (next question|repeat( the question)?|say (it|that) again|what was the question|repeat that) $/,
  hint: /^ (a |give me a |can i (get|have) a )?hint $|^ help me( out)? $|^ which (one )?(do you think|is it|would you (pick|say)) ?(it is)? $|^ which one do you think $/,
  idk: /^ (i )?(dont know|do not know|have no idea|no idea|no clue|not sure|(im|i am) not sure|not sure about (that|this)( one)?|idk|dunno|pass|skip( it| this( one)?| question)?|tell me( the answer)?|show me( the answer)?|give up|i give up|whats? the answer|what is the answer) $/,
  quiz: /^ (quiz|test|drill|grill) (me|time|please)( (on|about|with|over) (.+?))? $|^ (start|do|run|begin|give me|lets do|let us do|i want|play|take)( a| the| another| my| todays| daily| quick)* (trading )?quiz( (on|about) (.+?))? $|^ (another|daily|todays|trading|my|a) quiz $|^ quiz $|^ ask me (a|some|another|\d+) (trading )?questions?( (on|about) (.+?))? $/,
  quiz2: /^ (test my knowledge|give me (a|another|some) questions?|another question|ask me something( about trading)?|(quiz|test) my (trading )?knowledge|another (trading )?quiz( please)?|quiz me again) $/,
  lesson: /^ (teach|show) me (something|anything|one thing|a thing|a lesson|trading|a new thing|something new)( new)?( about| on)?( trading| the market| markets| nq| futures| the bots?)?( today)? $|^ (what is |give me |show me |start |do |lets do |tell me )?(the |my |a |another |todays |daily |next |new |todays trading |trading )+(trading )?lesson( (of|for) (the day|today)| today| please)? $|^ (lesson|learn something|teach me|teach me more|lets learn( something)?|i want to learn( something)?( about)?( trading)?|help me learn( trading)?|make me (a )?better (trader|at trading)|what can you teach me|another one please teach me|(give|tell) me (a|one|another) (trading )?(tip|trick|lesson|fact)( about trading)?( today)?|(give|tell) me something (useful|interesting) about trading) $/,
  next: /^ (how (do|can|should) i (get better|improve|become better)( at trading| as a trader)?|how (do|can) i become a better trader|what are my lessons?) $|^ what (should|can|do) i (learn|study|practi[sc]e|review)( next| today| now| about trading)* $|^ (what is |anything |any cards? |how many (cards|questions) (are )?)due( for review| to review)?( today)? $/,
  progress: /^ (how (am i|are we) doing (in|with|on) (my |the )?(lessons?|quiz(zes)?|learning|course)|(show |show me |what is |how is )?(my )?(learning|lesson|quiz|coach) (progress|score|streak|results?)|my progress|what have i learned( so far)?|what do i (keep )?(get|getting) wrong|what did i get wrong|my weak (spots?|points?)|what are my weak (spots?|points?)) $/,
  topics: /^ (what (lessons?|topics?) (do you have|are there|can (you teach|i learn))|(list|show me|show|all)( all)?( the| your)? (lessons|topics)|lesson list) $/,
  simpler: /^ (simpler|shorter|eli5|explain (it|that|this)( again)? (simpler|simply|easier|like im (5|five))|(make|say) (it|that) (simpler|shorter|easier)|in (plain|simple) (words|english)|i (dont|do not) (get|understand)( it| that)?|too (hard|long)|dumb it down) $/,
  example: /^ ((give|show) me )?(an?|another|one|a real) (real )?example $|^ (for )?example $|^ like what $|^ show me one $/,
  more: /^ (another one|one more|next one|next|more|another|teach me (another( one)?|more)|next lesson|tell me more) $/,
  bad: /^ (what (doesnt|does not|dont|do not|didnt|did not) work( in trading| for us| on nq| so far)?|what (have we|did we|has been) (rejected|ruled out|failed)|what (ideas|strategies) (failed|dont work|did not work|didnt work|were rejected)|what should i stop (believing|trying)|biggest trading myths?|trading myths?) $/,
  real: /^ (?:does|do|is|are|will|can) (?:lit|zlarior|atlas|the bots?|our (?:strategy|strategies|bots?|edge)|the strategy|my (?:bots?|strategy)) (?:really|actually|even) (?:\w+ ){0,2}(?:work|working|real|proven|legit|make money|profitable) $| (?:is|are|was) (?:lit|zlarior|atlas|the bots?|our \w+|it all|the backtests?) (?:just |only |all )?(?:luck|lucky|proven|legit) $| (trust|believe) (the|our|that|these|those) (backtests?|numbers|results) $/,
};
const TEACH = /^ (teach me|explain|explain to me|help me understand|tell me about|i want to (learn|understand)( about)?|a lesson (on|about)|give me a lesson (on|about)|lesson (on|about)|lets talk about|walk me through|break down|how do you explain) (?:about |on |the idea of |the concept of )?(.+?) $/;
const WHAT = /^ (?:what is|whats|what are|what does|what do you mean by|define|definition of|meaning of|what is the meaning of|what exactly is) (.+?)(?: mean| stand for)? $/;
const HOWW = /^ (?:how (?:does|do)) (.+?) work $|^ why (?:does|do|is|are) (.+?) (?:matter|important|useful)$/;
const WORKS = /^ (?:does|do) (?:the |an? )?(.+?) (?:really |actually |even |ever )*(?:work|help|matter|make money|have an edge|give an edge)(?: on nq| for us| for me| at all| in trading)? $|^ (?:is|are) (?:the |an? )?(.+?) (?:really |actually |even )*(?:useful|worth it|worth using|any good|a good idea|bullshit|bs|a scam|legit|overrated|reliable|real)(?: on nq| for us| at all)? $|^ (?:did|does|has|have) (?:we |anyone |you )?(?:ever )?(?:tried|try|tested) (?:the |an? )?(.+?) and (?:did it|does it|what happened).* $|^ why (?:dont|do not|doesnt|did|didnt) (?:we|the bots?|lit|atlas) (?:use|trade|like|need|reject) (?:the |an? )?(.+?) $|^ why (?:was|is|were|are) (?:the |an? )?(.+?) rejected $|^ should (?:i|we) (?:use|believe in|trust) (?:the |an? )?(.+?) $|^ what (?:did|does) (?:our |the )?(?:tests?|research) say about (?:the |an? )?(.+?) $/;
const TRADE = new RegExp(`^ (?:explain|break down|walk me through|review|analy[sz]e|go over|teach me|look at|help me understand) (?:to me )?(?:what happened (?:in|on|with) )?(?:my |our |the |that |atlas |lit |zlarior |atlass |lits |zlariors )*(?:last |latest |most recent |newest |first |second |2nd |best |worst |biggest |largest |losing |winning |live |real )*(?:atlas |lit |zlarior )?(?:trades?|loss|win|loser|winner)(?: (?:on|from|of) (?:atlas|lit|zlarior))?(?: (?:on |from |of )?(?:the )?${DAYW})?(?: (?:to me|for me|please))? $|^ why did (?:my|our|the|that|atlass|lits|zlariors|atlas|lit|zlarior) ?(?:last |latest |atlas |lit )*trades? (?:on ${DAYW} )?(?:lose|win|stop out|get stopped out?|fail|work|go wrong|close)(?: (?:on )?${DAYW})? $|^ why did (?:it|we|atlas|lit|zlarior) (?:enter|take that trade|get in|take it|take that|short|buy|go (?:long|short))(?: (?:on )?${DAYW})? $|^ why did (?:we|atlas|lit|zlarior) (?:lose|win|get stopped(?: out)?) ${DAYW} $|^ why did (?:we|atlas|lit|zlarior) (?:lose|win) (?:on ${DAYW}|(?:it is|the|our|my|that) (?:last |latest )?trade) $|^ what (?:happened (?:to|with|in|on)|was wrong with|went wrong (?:with|in|on)) (?:my|our|the) (?:last|latest) (?:atlas |lit )?(?:trade|loss) $|^ what did (?:i|we) do wrong (?:on|in|with) (?:my|our|the) (?:last|latest) (?:trade|loss) $|^ what (?:is|was) (?:my|our|the) (?:best|worst|biggest|largest) (?:live |real |atlas |lit )?(?:trade|win|loss)(?: (?:ever|so far))? $|^ (?:i )?(?:dont|do not) (?:understand|get) (?:my|our|the) last (?:trade|loss|win) $|^ was (?:my|our|the) last trade (?:a )?(?:good|bad|mistake|unlucky|a mistake)(?: trade)? $|^ what (?:can|do|should|did) (?:i|we) learn from (?:my|our|the|that) (?:last )?(?:trade|loss)(?: (?:on |from )?${DAYW})? $`);
const DAYQ = new RegExp(`^ (?:explain|break down|walk me through|review|analy[sz]e|go over|recap|teach me|what happened on|what went on|what did we do on)(?: (?:to me|the bots do|we do|it go|trading go|in trading|in the market|with the bots|the market do|nq do))?(?: (?:on|the|of|about|day|session|my|our|for))* ${DAYW}(?: (?:day|session|trading|trades?|in the market|to me|for me|please))? $`);
const WEEK = /^ (explain|review|break down|walk me through|analy[sz]e|go over|recap|teach me about) (the |this |last |our |my |past |trades |from )*(trading )?week(s (trading|trades))?( to me)? $|^ what (can|do|should|did) (i|we) learn (from )?(this|last|the) week $|^ what went wrong (this|last) week $|^ why (was|is) (this|last|the) week (so )?(bad|red|rough) $/;
const LEVELQ = /^ (?:explain|why (?:is|does|are)|what is(?: so special)?(?: at| about)?|tell me about|what is special about|how important is|whats at|walk me through) (?:the |nq |level |at |price |that |a )*(\d{5}(?:\.\d{1,2})?)(?: (?:level|price|line|area|zone|important|matter|on nq|for nq|special|about|so important|a level))* $/;
const LEVELS = /^ (?:explain|teach me|walk me through|help me understand) (?:the |these |those |todays |tomorrows |our |my |nq )*(?:key )?levels(?: (?:to me|for (?:today|tomorrow|monday|me)|on nq))? $/;
const WHYB = /^ (?:explain |teach me |tell me |show me |do you know )?(?:why|how) (?:does |do |would |is |are )?(?:the |our |my )?(?:bots?|strategy|lit|zlarior|atlas|it) (?:uses?|using|moves?|needs?|waits? for|waiting for|wants?|puts?|places?|sets?|has|have|takes?|looks? (?:for|at)|cares? about|ignores?|calculates?|finds?|picks?|chooses?) (.+?) $/;
/** the longest lesson name inside a phrase ("its stop to breakeven") */
const nameIn = (s) => { const q = ' ' + s.trim() + ' ', k = [...NAMES.keys()].filter((x) => x.length > 2 && (q.includes(` ${x} `) || q.includes(` ${x}s `))).sort((a, b) => b.length - a.length)[0]; return k ? byId[NAMES.get(k)] : null; };
const VERB = (v) => { const id = [[/^(enters?|gets? in|buys?|opens?)\b/, 'entry'], [/^(exits?|gets? out|takes? profit)\b/, 'target'], [/^(sizes?|risks?)\b/, 'sizing'], [/^trade (nq|futures|mnq)\b/, 'nq'], [/^read (the )?(market|chart)/, 'liquidity']].find((x) => x[0].test(v)); return id ? byId[id[1]] : null; };
/** a word inside a lesson that deserves its own sentence */
const WORDS = [[/^premium (and )?discount$/, 'Premium is the upper half of a price range, discount the lower half. The middle is called equilibrium.'], [/^(bull|bear) trap$/, 'A bull trap is a break above a high that fails and turns down; a bear trap is the same below a low.'], [/^(absorption)$/, 'Absorption is heavy buying or selling that does not move price, because someone is taking the other side.'], [/^(cvd|cumulative delta)$/, 'CVD is delta added up through the day: all the buying minus all the selling so far.'], [/^delta$/, 'Delta is the contracts that bought in a hurry minus the ones that sold in a hurry.'],
  [/^(point|points|point value)$/, 'One point is $20 on NQ and $2 on one MNQ, so a 100-point move is $200 on one micro.'], [/^margin$/, 'Margin is the deposit you need to hold a futures position. It is not the most you can lose.'], [/^volatility$/, 'Volatility is how much price moves, up or down. Traders measure it with the ATR and the VIX.'], [/^(tick|tick size|nq tick size)$/, 'A tick is NQ\'s smallest step: 0.25 points, $5 on NQ and $0.50 on one MNQ.'], [/^(poc|point of control)$/, 'The POC is the price where the most volume traded that day.'], [/^(limit order|limit entry)$/, 'A limit order fills only at your price or better, so it can also not fill at all.'], [/^gap fill$/, 'A gap fill is price trading back through the empty space between yesterday\'s close and today\'s open.'],
  [/^(stop loss|stop)$/, 'A stop loss is the exit you set before the trade: price reaches it and the trade closes, wrong idea, known loss.'], [/^slippage$/, 'Slippage is the difference between the price you expected and the price you got.'], [/^(rollover|roll over|contract roll|the roll|roll)$/, 'Rollover is moving from the NQ contract that is about to expire to the next contract.'], [/^(macd)$/, 'MACD compares a fast average of price with a slow one, to show if a move is speeding up.'],
  [/^(support|resistance|support and resistance)$/, 'Support is a price below where falls often stop, resistance one above where rises often stop.'], [/^(basis|futures basis)$/, 'Basis is the gap between the future\'s price and the index itself, and it shrinks to zero as the contract ends.'], [/^(ema|emas)$/, 'An EMA is a moving average that counts recent prices more.'], [/^vxn$/, 'VXN is the VIX for the Nasdaq-100: how big a move option traders expect over the next month.']];
const OLDER = /^(vix|floor|inactivity|consistency|room)$/;                      // his live VIX and account rules: the exact answers he already has
const OWNQ = (l) => !!l && !OLDER.test(l.id);
/** the coach's job for a sentence, or null. No quiz here: that needs the open question (pack.match) */
export function job(text) {
  const n = N(text); if (n.trim().length < 2 || n.length > 170) return null; let m;
  for (const k of ['progress', 'next', 'topics', 'bad', 'lesson']) if (RX[k].test(n)) return { k };
  if (RX.quiz2.test(n)) return { k: 'quiz' };
  if ((m = RX.quiz.exec(n))) { const t = (/ (?:on|about|with|over) (.+?) $/.exec(n) || [])[1] || ''; if (!t) return { k: 'quiz' }; const s = t.replace(/^(my) /, ''), l = lessonOf(s); if (l) return { k: 'quiz', l }; const tr = trackOf(s); if (tr) return { k: 'quiz', tr }; return /^(trading|the market|markets?|bots?|strategy|rules|setups?|anything|everything|it|this|that)$/.test(s) ? { k: 'quiz', on: /^(it|this|that)$/.test(s) ? 'last' : /setups?|bots?|strategy/.test(s) ? 'setups' : '' } : null; }
  if (LEVELS.test(n) && !/ teach /.test(n)) return { k: 'levels' };
  if ((m = TEACH.exec(n)) && lessonOf(m[m.length - 1])) return { k: 'lesson1', l: lessonOf(m[m.length - 1]) };
  if (m && /^ (teach|explain|help me understand|i want to learn|walk me through)/.test(n)) { const x = m[m.length - 1], v = /^(?:how|why|when|where|what) (?:does |do |to )?(?:the |our |my )?(?:bots?|strategy|lit|zlarior|atlas|it|we|you|i)? ?(.+)$/.exec(x), l = v ? lessonOf(v[1]) || VERB(v[1]) || nameIn(v[1]) : null; if (l) return { k: 'lesson1', l }; }
  if (CHANGE.test(n)) return null;
  if (WEEK.test(n)) return { k: 'week', last: / last week/.test(n) };
  if (TRADE.test(n)) return { k: 'trade' };
  if (DAYQ.test(n) && !/ (long|does|will) /.test(n)) return { k: 'day' };
  if ((m = LEVELQ.exec(n))) return { k: 'level', p: +m[1] };
  if (RX.real.test(n) && !/ how /.test(n) && !/ in (chop|trend)/.test(n)) return { k: 'real', bot: botOf(n) };
  if ((m = TEACH.exec(n))) { const s = m[m.length - 1], l = lessonOf(s); if (l) return { k: 'lesson1', l }; const tr = /^ (teach|a lesson|give me a lesson|lesson)/.test(n) ? trackOf(s) : null; return tr ? { k: 'lesson', tr } : null; }
  if ((m = WHYB.exec(n))) { const l = lessonOf(m[1]) || nameIn(m[1]); if (l) return { k: 'lesson1', l }; }
  if ((m = WORKS.exec(n)) && /^(ict|smart money( concepts?)?|smc|ict (concepts?|trading|strategy))$/.test(m.slice(1).find(Boolean) || '')) return { k: 'ict' };
  if ((m = WORKS.exec(n))) { const s = m.slice(1).find(Boolean) || '', l = lessonOf(s); return l ? (l.id === 'backtest' ? { k: 'real', bot: '' } : { k: 'works', l }) : / (rejected|tested|tried) |(trading|strategy|strategies|scalping|scalps?|breakouts?|following|patterns?|indicators?|candles?|entries|filters?) (really |actually |even |any )*(work|help|make money|good|useful|legit|reliable|worth it)/.test(n) && s.length > 3 && !/^(it|that|this|trading|the bots?|lit|atlas|zlarior)$/.test(s) ? { k: 'idea', s } : null; }
  if ((m = /^ (?:what is )?(?:the )?difference between (?:nq and mnq|mnq and nq) $|^ how do (?:i|you) read (?:an? |the )?(.+?) $/.exec(n))) { const l = m[1] ? lessonOf(m[1]) : byId.nq; if (l) return { k: 'lesson1', l }; }
  if ((m = /^ (?:how much|what) (?:is|are) (?:a |an |one |1 |the )?(point|tick)s? (?:worth|on (?:nq|mnq)|worth on (?:nq|mnq)|in dollars) $/.exec(n))) return { k: 'what', l: byId.nq, w: m[1] };
  if ((m = /^ (?:is )?(?:an? )?(\d{1,2}) ?(?:%|percent) win ?rate (?:any )?(?:good|bad|ok|okay|enough|high|low) $|^ what is a (?:good|bad|normal) win ?rate $/.exec(n))) return { k: 'wr', p: m[1] ? +m[1] : 0 };
  if ((m = WHAT.exec(n))) { const l = /^(the |a )?vix$/.test(m[1].trim()) || / (the|our|my|todays?|current) (gamma|vix|dix|vwap|poc|value area) | (now|today|right now|at) $/.test(n.replace(/^ what (is|are) the (dix|vix) $/, ' ')) ? null : lessonOf(m[1]); return OWNQ(l, m[1]) ? { k: 'what', l, w: m[1].replace(/^(a|an|the) /, '') } : null; }
  if ((m = HOWW.exec(n))) { const l = lessonOf(m[1] || m[2] || ''); return l ? { k: 'lesson1', l } : null; }
  return null;
}
const TRK = [['bot', /^(lit|the bot|how the bot (works|thinks)|the strategy|our strategy)$/], ['risk', /^(risk|money|risk management|money management|money and risk)$/], ['proof', /^(luck|statistics|stats|testing|backtests|proof|luck or real)$/], ['market', /^(the market|markets?|reading the market|market reading)$/], ['tools', /^(tools|famous tools|ict|smart money|smart money concepts|smc)$/], ['rules', /^(mffu|the rules|rules|account rules|prop rules|mffu rules)$/], ['head', /^(psychology|mindset|the head game|head game|trading psychology)$/]];
function trackOf(s) { s = s.replace(/^(my|our) /, ''); const h = TRK.find((x) => x[1].test(s)); return h ? h[0] : null; }

const short = (l) => { const t = low(l.t).replace(/^the /i, ''); return l.t.indexOf(',') < 0 && t.split(' ').length < 4 && lessonOf(t) === l ? t : l.say[0] || t; };                 // the name he would say

/* ------------------------------------------------------------------------------------------------ the order of the course: a mix of tracks, easy first */
const FIRST = ['r', 'liquidity', 'sample', 'stop', 'streaks', 'sweep', 'gamma', 'backtest', 'floor', 'inducement', 'vix', 'winrate'];
export const COURSE = (() => { const left = LESSONS.filter((l) => FIRST.indexOf(l.id) < 0), by = Object.keys(TRACKS).map((k) => left.filter((l) => l.tr === k)), out = FIRST.slice(); for (let i = 0; by.some((b) => b[i]); i++) by.forEach((b) => { if (b[i]) out.push(b[i].id); }); return out; })();

/* ------------------------------------------------------------------------------------------------ an answer to a question with options */
const LET = { a: 0, eh: 0, ay: 0, hey: 0, b: 1, be: 1, bee: 1, c: 2, see: 2, sea: 2, d: 3, dee: 3, '1': 0, '2': 1, '3': 2, '4': 3, one: 0, two: 1, three: 2, four: 3, first: 0, second: 1, third: 2, fourth: 3, last: -1 };
const PRE = '(?:(?:is it|its|it is|i think|i think its|i say|id say|ill say|i pick|i choose|ill go with|going with|probably|maybe|answer|the answer is|my answer is|option|letter|number|the) )*';
const LETRX = new RegExp(`^ ${PRE}(a|b|c|d|eh|ay|be|bee|see|sea|dee|1|2|3|4|one|two|three|four|first|second|third|fourth|last)(?: (?:one|option|answer))?(?: (?:please|i think|final answer|probably))? $`);
const ASKS = /^ (what|whats|when|whens|where|wheres|who|which|how|why|is|are|am|was|were|do|does|did|can|could|will|would|should|show|open|tell|give|teach|explain|quiz|remind|add|play|set|turn|search|find|read|compare) /;
const STOPW = /^(a|an|the|is|it|its|of|to|and|or|i|think|in|on|at|for|you|your|be|that|this|with|by)$/;
const toks = (s) => N(s).trim().replace(/\$/g, '').split(' ').filter((w) => w && !STOPW.test(w));
/** -> index of the option he meant, or -1. strict: a letter / position only (a paused quiz) */
export function pickOf(text, opts, strict) {
  const n = N(text), m = LETRX.exec(n), list = arr(opts);
  if (m) { const w = m[1], i = LET[w], bare = n.trim().split(' ').length <= 2 || / last (one|option|answer) $/.test(n); const asText = /^\d$|^(one|two|three|four)$/.test(w) ? list.findIndex((o) => { const t = toks(o); return t.length === 1 && t[0] === w; }) : -1; if (asText >= 0) return asText; if (/^(hey|see|be|sea|last)$/.test(w) && !bare) return -1; const k = i < 0 ? list.length - 1 : i; return k < list.length ? k : -1; }
  const b1 = /^ ([bcd]) [a-z0-9$%+-]/.exec(n); if (b1 && !strict && LET[b1[1]] < list.length) return LET[b1[1]];
  if (strict || (ASKS.test(n) && !list.some((o) => N(o) === n)) || n.trim().split(' ').length > 14) return -1;
  const eq = list.findIndex((o) => N(o) === n); if (eq >= 0) return eq;
  const yn = /^ (yes|yeah|yep|no|nope|nah)( it (does|is)( not)?)? $/.exec(n); if (yn) { const w = /^(y)/.test(yn[1]) ? 'yes' : 'no', hit = list.map((o, i) => [N(o).split(' ')[1], i]).filter((x) => x[0] === w); return hit.length ? hit[0][1] : -1; }
  const T = toks(text); if (!T.length) return -1;
  const sc = list.map((o) => { const O = toks(o), k = T.filter((w) => O.indexOf(w) >= 0).length; return k / Math.max(1, Math.min(O.length, 4)) * (k / T.length); }), best = Math.max(...sc), i = sc.indexOf(best);
  return best >= 0.45 && sc.filter((x) => x > best * 0.75).length === 1 ? i : -1;
}
const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
const shuffle = (list, seed) => { const a = list.slice(); let h = hash(seed); for (let i = a.length - 1; i > 0; i--) { h = Math.imul(h ^ (h >>> 13), 1540483477) >>> 0; const j = h % (i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };

/* ================================================================================================ the pack */
const P = (props, req) => ({ type: 'object', properties: props, required: req || [] }), STR = (description) => ({ type: 'string', description });
export const DEFS = [
  { name: 'coach_lesson', description: 'A short trading lesson from his own coach: what it is, how his bots use it, whether it passed his tests, today\'s number. Topics: ' + LESSONS.map((l) => l.id).join(', ') + '.', parameters: P({ topic: STR('The topic, or leave out for today\'s lesson.') }) },
  { name: 'coach_trade', description: 'Explains one live trade step by step: why the bot entered, why it ended that way, whether the backtest took it too, what to learn.', parameters: P({ day: STR('YYYY-MM-DD, or leave out for the last trade.'), bot: STR('LIT or ATLAS, optional.') }) },
  { name: 'coach_day', description: 'Explains one trading day since 2021: what NQ did, what the bots took, what they passed on and why.', parameters: P({ day: STR('YYYY-MM-DD') }, ['day']) },
  { name: 'coach_level', description: 'What an NQ price level is, how likely it is reached next session, and how much that is worth.', parameters: P({ price: { type: 'number', description: 'The price, for example 28283.' } }, ['price']) },
  { name: 'coach_tested', description: 'Did an idea work when it was tested? A plain verdict with the date of the test.', parameters: P({ idea: STR('A few words: "vwap", "order blocks", "moving averages".') }, ['idea']) },
];

export function createCoachPack(opts) {
  const o = obj(opts), site = typeof o.site === 'string' && o.site ? o.site : BASE;
  const now = () => { try { const v = typeof o.now === 'function' ? o.now() : Date.now(), t = v instanceof Date ? v.getTime() : +v; return Number.isFinite(t) ? t : Date.now(); } catch (_) { return Date.now(); } };
  const today = () => etDay(now());
  const store = () => { try { return o.storage !== undefined ? o.storage : typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const href = (p) => { try { return new URL(p, site).href; } catch (_) { return '../' + p; } }, L = (p, label) => ({ href: href(p), label });
  const PAGE = () => L('jarvis/coach/index.html', 'Open the lesson'), BOOK = () => L('nq/index.html', 'Open NQ');
  const mem = new Map();
  async function get(path) {
    const h = mem.get(path); if (h && Date.now() - h.at < 60e3) return h.p;
    const p = (async () => {
      if (typeof o.getJSON === 'function') return o.getJSON(path);
      const c = typeof AbortController === 'function' ? new AbortController() : null, tm = setTimeout(() => { if (c) c.abort(); }, 9000);
      try { const r = await fetch(new URL(path, site).href, { cache: 'no-cache', signal: c ? c.signal : undefined }); return r && r.ok ? await r.json() : null; } finally { clearTimeout(tm); }
    })().then((j) => (j && typeof j === 'object' ? j : null)).catch(() => null);
    mem.set(path, { at: Date.now(), p }); return p;
  }
  const dn = (d) => { d = String(d || '').slice(0, 10); if (!YMD.test(d)) return ''; return dayFmt(d, { weekday: 'short', month: 'short', day: 'numeric', ...(d.slice(0, 4) !== today().slice(0, 4) ? { year: 'numeric' } : {}) }); };
  const asof = (label, d) => (YMD.test(String(d || '').slice(0, 10)) ? `${label} · ${dn(d)}` : label);

  /* ---------------------------------------------------------------------------------------------- his progress: this phone only */
  let memo = null;                                                             // when storage is blocked the visit still works
  const fresh = () => ({ v: 1, c: {}, days: [], done: {}, today: null, quiz: null, last: null });
  function load() { try { const s = store(), j = s ? JSON.parse(s.getItem(KEY) || 'null') : null; if (isObj(j) && j.v === 1) return { ...fresh(), ...j, c: obj(j.c), done: obj(j.done), days: arr(j.days) }; } catch (_) { /* a broken save = a fresh start */ } return memo || fresh(); }
  function save(s) { memo = s; try { const t = store(); if (t) t.setItem(KEY, JSON.stringify(s)); } catch (_) { /* full or blocked: this visit only */ } return s; }
  const cardId = (l, i) => `${l.id}.${i}`;
  const cardOf = (id) => { const [a, b] = String(id).split('.'), l = byId[a]; return l && l.q[+b] ? { l, i: +b, q: l.q[+b] } : null; };
  const due = (s) => { const t = today(); return Object.keys(s.c).filter((id) => cardOf(id) && s.c[id].due <= t).sort((a, b) => (s.c[a].due < s.c[b].due ? -1 : 1)); };
  const streak = (s) => { const D = new Set(s.days); let d = today(), n = 0; if (!D.has(d)) d = plus(d, -1); while (D.has(d)) { n++; d = plus(d, -1); } return n; };
  function mark(s) { const t = today(); if (s.days.indexOf(t) < 0) s.days = s.days.concat(t).slice(-120); }
  function grade(s, id, ok) { const c = obj(s.c[id]), b = ok ? Math.min((c.b == null ? -1 : c.b) + 1, STEPS.length - 1) : 0; s.c[id] = { b, due: plus(today(), ok ? STEPS[b] : 1), n: (c.n || 0) + 1, ok: (c.ok || 0) + (ok ? 1 : 0), last: today(), bad: ok ? c.bad || 0 : (c.bad || 0) + 1 }; }
  /** today's lesson: the same one all day; the first of the course he has not done (all done = the one longest ago) */
  function todays(s, tr) {
    const t = today(); if (!tr && s.today && s.today.d === t && byId[s.today.id]) return byId[s.today.id];
    const list = tr ? LESSONS.filter((l) => l.tr === tr).map((l) => l.id) : COURSE, id = list.find((x) => !s.done[x]) || list.slice().sort((a, b) => (String(s.done[a]) < String(s.done[b]) ? -1 : 1))[0];
    if (!tr) s.today = { d: t, id }; return byId[id];
  }
  function nextOne(s) { const cur = obj(s.last).id, id = COURSE.find((x) => !s.done[x] && x !== cur) || COURSE[(COURSE.indexOf(cur) + 1) % COURSE.length]; return byId[id]; }
  const upNext = (s) => (s.today && s.today.d === today() && s.done[s.today.id] ? nextOne(s) : todays(s));

  /* ---------------------------------------------------------------------------------------------- the numbers a lesson shows: file + date, or nothing */
  const spans = async (bot) => { const j = obj(await get(`nq/strats/${bot === 'ATLAS' ? 'atlas' : 'lit'}.json`)), S = arr(j.spans).filter(isObj), to = obj(j.data_to); return { j, to, h1: S.find((x) => /H1$/.test(x.k)), h2: S.find((x) => /2026 Jul/.test(x.k)), old: S.find((x) => /^2021/.test(x.k)), live: await liveOf(bot) }; };
  /** live rows by the strategy that fired them (trading/trades.json; the strategy file still counts one ATLAS signal as LIT) */
  const liveRows = async () => arr(obj(await get('trading/trades.json')).trades).filter((t) => isObj(t) && t.src === 'live' && !HIDDEN.test(t.bot) && num(t.usd) != null);
  async function liveOf(bot) { const g = {}; for (const t of (await liveRows()).filter((x) => x.bot === bot)) { const k = [t.day, t.hm, t.side].join('|'); if (g[k]) g[k].usd += t.usd; else g[k] = { ...t }; } const L = Object.values(g); if (!L.length) return null;      /* a trade copied to several accounts counts once, like everywhere else */ const sum = (a) => a.reduce((x, t) => x + t.usd, 0), W = L.filter((t) => t.usd > 0), D = L.filter((t) => t.usd < 0), d = L.map((t) => t.day).sort(); return { n: L.length, net: sum(L), win: Math.round(W.length / L.length * 1000) / 10, pf: D.length ? Math.round(sum(W) / -sum(D) * 100) / 100 : null, from: d[0], to: d[d.length - 1] }; }
  const trades = (j, src) => { const C = arr(j.cols), ix = Object.fromEntries(C.map((c, i) => [c, i])); return arr(j.trades).filter((r) => Array.isArray(r) && r[ix.src] === src).map((r) => Object.fromEntries(C.map((c) => [c, r[ix[c]]]))).map((t) => ({ ...t, side: t.side === 1 || t.side === 'LONG' ? 'LONG' : t.side === -1 || t.side === 'SHORT' ? 'SHORT' : t.side })); };
  const weeks = async () => { const j = obj(await get('nq/week_review.json')); return { j, W: arr(j.weeks).filter(isObj) }; };
  const LV = {
    levels: async () => { const j = obj(await get('nq/hubs/liquidity.json')), Ls = arr(j.levels).filter((x) => isObj(x) && num(x.price) != null), up = Ls.filter((x) => x.side === 'above').sort((a, b) => a.price - b.price)[0], dnn = Ls.filter((x) => x.side === 'below').sort((a, b) => b.price - a.price)[0]; return up && dnn ? { t: `Nearest to the last close (${px(j.price)}): ${px(up.price)} above (${up.name}) and ${px(dnn.price)} below (${dnn.name}).`, f: asof('Liquidity map', j.asof) } : null; },
    setups: async (id) => { const { W } = await weeks(), w = W.find((x) => arr(obj(x.rejected).why).length); if (!w) return null; const y = arr(w.rejected.why).filter((x) => num(x.n)), n = num(w.rejected.replay_n) || y.reduce((a, x) => a + x.n, 0), want = { sweep: 'sweep too shallow', inducement: 'no inducement', displacement: 'displacement too small', entry: 'never filled' }[id], h = y.find((x) => x.why === want); return { t: `In the week of ${w.label}, the replay had LIT pass on ${plural(n, 'setup')}${h ? `, ${h.n} of them for "${want}"` : `. Most common reason: "${y[0].why}" (${y[0].n})`}.`, f: `Week in review · ${w.label}`, v: { kind: 'bars', title: `Why LIT passed, ${w.label}`, unit: '', data: { items: y.slice(0, 6).map((x) => [cap(x.why), x.n]) }, from: `Week in review · ${w.label}` } }; },
    sweeps: async () => LV.setups('sweep'),
    be: async () => { const { W } = await weeks(), all = []; W.forEach((w) => arr(w.accounts).forEach((a) => arr(a.trades).forEach((t) => { if (t.mode === 'live' && t.exit === 'BE') all.push(t); }))); const sv = all.filter((t) => num(t.be_saved)); if (!all.length) return null; const sum = sv.reduce((a, t) => a + t.be_saved, 0); return { t: `In the ${W.length} weeks on file, ${plural(all.length, 'live trade')} (all accounts) ended at breakeven.${sum > 0 ? ` On ${sv.length} of them the old stop would have been hit: about ${usd(sum)} not lost.` : ''}`, f: `Week in review · to ${dn(W[0].key ? plus(W[0].key, 4) : '')}` }; },
    record: async () => { const [A, B] = await Promise.all([spans('LIT'), spans('ATLAS')]), one = (n, s) => (s.live && s.h2 ? `${n} live: ${s.live.win}% of ${plural(s.live.n, 'trade')} won${s.live.pf == null ? '' : `, profit factor ${s.live.pf}`}. Backtest since July: ${s.h2.win}% of ${s.h2.n}, profit factor ${s.h2.pf}.` : ''), t = [one('LIT', A), one('ATLAS', B)].filter(Boolean).join('\n'); return t ? { t, f: asof('Trades + strategy files', obj(A.to).backtest), v: A.h2 && B.h2 && A.live && B.live ? { kind: 'bars', title: 'Win rate', unit: '%', data: { items: [['LIT live', A.live.win], ['LIT backtest', A.h2.win], ['ATLAS live', B.live.win], ['ATLAS backtest', B.h2.win]] }, from: asof('Strategy files', obj(A.to).backtest) } : null } : null; },
    streak: async () => { const j = obj(await get('nq/strats/lit.json')), bt = trades(j, 'backtest').filter((t) => String(t.day) >= '2026-01-01').sort((a, b) => a.t - b.t); if (bt.length < 20) return null; let run = 0, best = 0, end = ''; bt.forEach((t) => { if (num(t.r) > 0.1) run = 0; else { run++; if (run > best) { best = run; end = t.day; } } }); return { t: `LIT's 2026 backtest had ${plural(best, 'trade')} in a row without a winner (it ended ${dn(end)}), out of ${bt.length}.`, f: asof('LIT backtest', obj(j.data_to).backtest) }; },
    halves: async () => { const s = await spans('LIT'); return s.h1 && s.h2 && s.old ? { t: `LIT backtest, a month: ${usdS(s.h1.usd_mo)} in Jan-Jun 2026 (where it was picked), ${usdS(s.h2.usd_mo)} from July on, ${usdS(s.old.usd_mo)} in 2021-25.`, f: asof('LIT backtest', obj(s.to).backtest), v: { kind: 'bars', title: 'LIT backtest, $ a month', unit: '$', data: { items: [['Jan-Jun 2026', s.h1.usd_mo], ['Jul-Dec 2026', s.h2.usd_mo], ['2021-25', s.old.usd_mo]] }, from: asof('LIT backtest', obj(s.to).backtest) } } : null; },
    mill: async () => { const j = obj(await get('brain/learn.json')), m = obj(obj(j.learning).ideamill); return num(m.tested) && num(m.survivors) != null ? { t: `Our idea mill has tried ${m.tested.toLocaleString('en-US')} ideas on NQ. ${m.survivors === 0 ? 'None' : m.survivors} survived every check.`, f: asof('Bot brains, idea mill', m.data_end) } : null; },
    liveN: async () => { const [A, B] = await Promise.all([spans('LIT'), spans('ATLAS')]); return A.live && B.live ? { t: `LIT has ${plural(A.live.n, 'live trade')} and ATLAS ${B.live.n}. The LIT number is far too small to judge it by${B.live.n < 100 ? ', and ATLAS\'s is still thin' : ''}.`, f: asof('Trades (live)', B.live.to) } : null; },
    draw: async () => { const j = obj(await get('nq/hubs/liquidity.json')), a = obj(obj(j.draw_score).all); return num(a.tries) && num(a.base_hits) != null ? { t: `Our own level model named a target and it was reached ${pct(a.hits / a.tries)} of ${a.tries.toLocaleString('en-US')} sessions. Just using distance: ${pct(a.base_hits / a.base_tries)}. So the clever part adds about ${Math.max(0, Math.round((a.hits / a.tries - a.base_hits / a.base_tries) * 100))} in 100.`, f: asof('Liquidity map', j.asof) } : null; },
    atr: async () => { const j = obj(await get('nq/lit_regime.json')); return num(j.atr_today) && num(j.atr_normal) ? { t: `The 5-minute ATR on NQ is about ${j.atr_today} points now (normal: ${j.atr_normal}). So half an ATR, LIT's minimum sweep, is about ${Math.round(j.atr_today / 2)} points.`, f: asof('LIT market state', j.asof) } : null; },
    vix: async () => { const j = obj(await get('nq/hubs/vol.json')), l = obj(j.latest), v = arr(l.vix), x = arr(l.vxn); return num(v[1]) ? { t: `The VIX closed at ${v[1]}: about ${(v[1] / 15.87).toFixed(1)}% on a normal S&P day.${num(x[1]) ? ` VXN ${x[1]}: about ${(x[1] / 15.87).toFixed(1)}% on the Nasdaq-100.` : ''}`, f: asof('Volatility weather', v[0]) } : null; },
    gamma: async () => { const j = obj(await get('nq/hubs/gamma.json')), l = obj(j.last), r = obj(j.next_range); return num(l.gex) != null ? { t: `Latest: ${l.gex > 0 ? '+' : ''}${l.gex} bn per 1% move, ${l.gex >= 0 ? 'positive' : 'negative'}${num(obj(j.streak).days) ? ` for ${plural(j.streak.days, 'day')}` : ''}.${num(r.lo) ? ` After readings like this, NQ's next day usually ranged ${r.lo} to ${r.hi} points${num(r.neg_mid) ? `, against about ${r.neg_mid} when gamma is negative` : ''}.` : ''}`, f: asof('Gamma field (SqueezeMetrics, S&P 500)', l.date), v: arr(j.rows).length > 5 ? { kind: 'line', title: 'Dealer gamma, last 30 days', unit: 'bn', data: { points: arr(j.rows).slice(-30).map((q) => [dn(q[0]).replace(/^\S+ /, ''), q[1]]) }, from: asof('Gamma field', l.date) } : null } : null; },
    dix: async () => { const j = obj(await get('nq/hubs/gamma.json')), l = obj(j.last), d = obj(j.dix); return num(l.dix) ? { t: `Latest: ${(l.dix * 100).toFixed(1)}%${num(d.d20) ? ` (20-day average ${(d.d20 * 100).toFixed(1)}%)` : ''}.`, f: asof('Gamma field (SqueezeMetrics)', l.date) } : null; },
    reject: async () => { const j = obj(await get('nq/hubs/liquidity.json')), a = obj(obj(j.periods).all); return num(a.rej_rate) ? { t: `Over ${plural(a.days, 'session')}, the first touch of a level bounced ${pct(a.rej_rate)} of the time. That is close to a coin flip.`, f: asof('Liquidity map', j.asof) } : null; },
    vwap: async () => { const j = obj(await get('nq/hubs/liquidity.json')), l = arr(j.levels).find((x) => isObj(x) && x.kind === 'VWAP'); return l && num(j.price) ? { t: `The last session's VWAP was ${px(l.price)}. NQ closed ${pts(Math.abs(j.price - l.price))} points ${j.price >= l.price ? 'above' : 'below'} it.`, f: asof('Liquidity map', j.asof) } : null; },
    value: async () => { const j = obj(await get('nq/hubs/orderflow.json')), v = arr(j.today).find((x) => isObj(x) && /POC/.test(x.k)), m = v && /([\d.]+) \/ ([\d.]+) \/ ([\d.]+)/.exec(v.v); return m ? { t: `Last full New York session: busiest price ${px(+m[1])}, value from ${px(+m[3])} to ${px(+m[2])}.`, f: asof('Order flow', j.asof) } : null; },
    flow: async () => { const j = obj(await get('nq/hubs/orderflow.json')), m = /Tape patterns: (\d+) of (\d+)[^.]*?on (\d+) days/.exec(String(j.headline || '')); return m ? { t: `${+m[1] === 0 ? 'None' : m[1]} of ${m[2]} tape patterns predicted the next hour better than the clock, on ${m[3]} days of our own recordings. Few days, so not the last word.`, f: asof('Order flow', j.asof) } : null; },
    gapfill: async () => { const j = obj(await get('nq/hubs/dayplan.json')), g = arr(j.today).find((x) => isObj(x) && /^Gap fill/.test(x.k)), u = g && /usual (\d+%)/.exec(g.why); return g && u ? { t: `NQ's gap usually fills on ${u[1]} of days. For the last planned session the model said ${g.v}.`, f: asof('Day plan', j.asof) } : null; },
    news: async () => { const j = obj(await get('nq/news_week.json')), t = today(), e = arr(j.events).filter((x) => isObj(x) && x.date >= t).slice(0, 3); return e.length ? { t: 'Next: ' + e.map((x) => `${x.title}, ${dn(x.date)} at ${hm12(x.time)} ET`).join('; ') + '.', f: asof('News calendar', j.built) } : null; },
    curve: async () => { const l = obj(obj(await get('nq/hubs/vol.json')).latest), a = arr(l.vix9d), c = arr(l.vix3m); return num(a[1]) && num(c[1]) ? { t: `9-day VIX ${a[1]}, 3-month ${c[1]}: ${a[1] < c[1] ? 'contango, the calm shape' : 'backwardation, the stressed shape'}.`, f: asof('Volatility weather', a[0]) } : null; },
    ib: async () => { const j = obj(await get('nq/hubs/liquidity.json')), g = arr(j.today).find((x) => isObj(x) && x.k === 'Initial balance'), m = g && /one side (\d+%), both (\d+%), none (\d+%)/.exec(g.v), d = g && /last (\d+)/.exec(g.why); return m ? { t: `On ${d ? `the last ${d[1]} days` : 'recent days'}, price left it on one side ${m[1]} of the time, on both ${m[2]}, and stayed inside ${m[3]}.`, f: asof('Liquidity map', j.asof) } : null; },
    room: async () => { const j = obj(await get('board/board.json')), A = arr(j.accounts).filter((a) => isObj(a) && num(a.room) != null && a.status === 'live' && !HIDDEN.test(a.name)); if (!A.length) return null; const a = A.slice().sort((x, y) => x.room - y.room)[0]; return { t: `Closest to its floor right now: ${a.name}, ${usd(a.room)} away.`, f: asof("The PC's last report", num(a.src_t) ? etDay(a.src_t * 1000) : ''), v: { kind: 'compare', title: 'Room to the floor', unit: '$', data: { items: A.slice(0, 6).map((x) => ({ name: x.name, value: Math.round(x.room), max: / 50K/.test(x.plan || '') ? 2000 : 1000 })) }, from: "The PC's last report" } }; },
    clock: async () => { const { W } = await weeks(), c = arr(obj(W[0]).clock).filter((x) => isObj(x) && YMD.test(x.hard)).sort((a, b) => (a.hard < b.hard ? -1 : 1)); return c.length && c[0].hard >= today() ? { t: `First clock to run out: ${c[0].name}, last trade ${dn(c[0].last_fill)}, so it needs one by ${dn(c[0].hard)}.`, f: asof('Week in review', obj(await get('nq/week_review.json')).today) } : null; },
    hands: async () => { const j = obj(await get('nq/missed_ledger.json')), g = obj(j.taken_gap), a = Object.keys(g).filter((k) => /hand close/.test(k)).map((k) => g[k]).filter((x) => num(x.n)), n = a.reduce((s, x) => s + x.n, 0), u = a.reduce((s, x) => s + x.usd, 0); return n ? { t: `Since ${dn(j.since)}, ${plural(n, 'trade')} closed by hand or with a moved stop ended ${usd(Math.abs(u))} ${u < 0 ? 'worse' : 'better'} than the bot's own exit in the backtest.`, f: asof('Missed trades ledger', j.live_ledger_to) } : null; },
    lastR: async () => { const g = (await liveTrades()).G[0]; if (!g || !num(g.r)) return null; return { t: `Your last live trade: ${g.bot}, ${dn(g.day)}, ${usdS(g.usd, true)} in all, about ${g.r > 0 ? '+' : ''}${g.r.toFixed(1)}R.`, f: asof('Week in review', g.day) }; },
  };
  const live = async (l) => { const f = l && LV[l.live]; if (!f) return null; try { return await f(l.id); } catch (_) { return null; } };
  const when = async (ref) => { const w = arr(obj(await get('archive/index.json')).writeups).find((x) => isObj(x) && x.slug === ref); return w ? w.date : ''; };
  const VW = { yes: 'Does it work? Yes, in our tests.', no: 'Does it work? Not in our tests.', context: 'Does it work? As background only.', rule: '' };

  /* ---------------------------------------------------------------------------------------------- a lesson */
  async function lesson(l, how, word) {
    const s = load(), kind = how || 'lesson'; s.last = { k: 'lesson', id: l.id, at: now() };
    if (kind === 'lesson' && !s.done[l.id]) { s.done[l.id] = today(); mark(s); } save(s);
    const [v, d] = await Promise.all([live(l), l.ok && l.ok.ref ? when(l.ok.ref) : '']);
    const ok = l.ok ? `${VW[l.ok.v]} ${l.ok.s}${d ? ` (${dn(d)})` : ''}`.trim() : '', num1 = v ? v.t : '';
    const own = (WORDS.find((x) => x[0].test(String(word || '').trim())) || [])[1];
    const one = (t) => (/^.*?[a-z0-9%)"][.!](?= [A-Z0-9"]|$)/.exec(t.split('\n')[0]) || [t])[0], extra = num1 ? one(num1) : own && (l.id === 'openinterest' || /^premium/.test(word)) ? '' : ok ? ok.replace(/^Does it work\? /, 'Does it work? ') : one(l.bot || l.b[0]);
    const lines = kind === 'what' ? [own || one(l.d), extra] : [`${l.t}. ${l.d}`, l.b.join(' '), l.bot ? `Your bots: ${l.bot}` : '', num1 ? `Real numbers: ${num1}` : '', ok, `Say "quiz me on it" for ${l.q.length} quick questions.`];
    return { text: lines.filter(Boolean).join('\n'), say: kind === 'what' ? [own || one(l.d), extra].filter(Boolean).join(' ') : [l.d, l.b[0], ok].filter(Boolean).join(' '), from: [v ? v.f : '', l.src !== G0 ? l.src : 'General trading knowledge'].filter(Boolean).join('; '), links: [L('jarvis/coach/index.html#' + l.id, 'Open the lesson')], follow: kind === 'what' ? [`Teach me about ${short(l)}`, `Quiz me on ${short(l)}`, 'Teach me something'] : ['Quiz me on it', 'Give me an example', 'Teach me another one'], visual: v && v.v ? v.v : null, intent: 'coach_' + kind, lesson: l.id };
  }
  const G0 = 'general trading knowledge';
  async function works(l) {
    const s = load(); s.last = { k: 'lesson', id: l.id, at: now() }; save(s);
    if (!l.ok) { const v = await live(l); return { text: [`No test of ours says yes or no on "${low(l.t)}" as a way to make money. ${l.d}`, v ? v.t : ''].filter(Boolean).join('\n'), say: l.d, from: v ? v.f : l.src, links: [L('jarvis/coach/index.html#' + l.id, 'Open the lesson')], follow: [`Teach me about ${short(l)}`, 'What does not work?'], intent: 'coach_works', lesson: l.id }; }
    const d = l.ok.ref ? await when(l.ok.ref) : '', a = { yes: 'Yes, in our tests.', no: 'Not in our tests.', context: 'As background, not as a signal.', rule: '' }[l.ok.v];
    return { text: [`${l.t.replace(/^The /, '')}: ${low(a)} ${l.ok.s}`, l.bot || '', 'A test covers the versions we tried on NQ, not every way someone may use it.'].filter(Boolean).join('\n'), say: `${a} ${l.ok.s}`, from: `${l.ok.ref ? 'Research archive' : 'Tested ideas list'}${d ? ' · tested ' + dn(d) : ''}`, links: [L('research/index.html', 'Open the research')], follow: [`Teach me about ${short(l)}`, 'What does not work?', 'Quiz me'], intent: 'coach_works', lesson: l.id };
  }
  /** an idea the book has no lesson for: the archive's write-ups, every word must be in the title */
  async function idea(s) {
    const ws = N(s).trim().split(' ').filter((w) => w.length > 2 && !STOPW.test(w) && !/^(trading|strategy|strategies|trade|trades)$/.test(w)).map((w) => w.replace(/(ing|s)$/, '')); if (!ws.length) return null;
    const all = arr(obj(await get('archive/index.json')).writeups).filter((w) => isObj(w) && !HIDDEN.test(w.title + w.summary)).sort((a, b) => (a.date < b.date ? 1 : -1)), has = (f) => all.filter((w) => ws.every((x) => f(w).toLowerCase().includes(x)));
    const T = has((w) => String(w.title)), A = T.length || ws.length < 2 ? T : has((w) => `${w.title} ${w.summary}`);
    if (!A.length) return arr(obj(await get('archive/index.json')).writeups).length ? { text: `I find no test called "${clean(s, 50)}" in the archive, so I will not call it good or bad.\nAny idea is judged the same way: both halves of 2026 and 2021-25, costs in.`, say: `I find no test called ${clean(s, 50)} in the archive, so I will not call it good or bad.`, from: 'Research archive', links: [L('research/index.html', 'Open the research')], follow: ['What does not work?', 'Teach me about overfitting'], intent: 'coach_idea' } : null;
    const w = A[0], v = { rejected: 'It was rejected', adopted: 'It was adopted', promising: 'It looked promising, not adopted', finding: 'It is a finding, not a rule', info: 'It is on file as information' }[w.status] || 'It is on file';
    return { text: `${v}: ${clean(String(w.title).replace(/\s*\(20\d\d-\d\d-\d\d\)/, ''), 200)}.\nTested ${dn(w.date)}. The details are in the research archive.`, say: `${v}, tested ${dn(w.date)}.`, from: `Research archive · ${dn(w.date)}`, links: [L('research/index.html', 'Open the research')], follow: ['What does not work?', 'Teach me about overfitting'], intent: 'coach_idea' };
  }
  async function goodRate(p) {
    const w = p > 0 && p < 100 ? p : 0, need = (x) => ((100 - x) / x).toFixed(1).replace(/\.0$/, ''), v = await LV.record();
    return { text: [w ? `It depends on the size of the wins. At ${w}% you break even when a win is ${need(w)} times a loss; anything bigger makes money, before costs.` : `There is no good number alone. At 30% a win must be ${need(30)} times a loss to break even, at 50% the same size, at 70% only ${need(70)} times.`, v ? v.t : ''].filter(Boolean).join('\n'), say: w ? `It depends on the size of the wins. At ${w} percent, a win must be ${need(w)} times a loss to break even.` : `There is no good number alone. It depends on how big the wins are.`, from: v ? v.f : 'Arithmetic', links: [L('jarvis/coach/index.html#winrate', 'Open the lesson')], follow: ['Teach me about profit factor', 'Quiz me on win rate'], intent: 'coach_rate', visual: v && v.v ? v.v : null };
  }
  function ict() {
    const L4 = ['orderblock', 'fvg', 'smt', 'bos'].map((id) => byId[id]).filter((l) => l && l.ok), y = byId.sweep;
    return { text: ['Parts of it. The one idea that carries LIT is the sweep: price takes the stops at an obvious level, then turns.', ...L4.map((l) => `${l.t}: ${l.ok.s}`), 'So: one good idea inside a lot of names. And LIT itself is not proven live yet.'].join('\n'), say: 'Parts of it. The sweep is the idea that carries LIT. Order blocks and S M T failed our tests.', from: 'Research archive, STRATEGY.md', links: [L('research/index.html', 'Open the research')], follow: [`Teach me about ${short(y)}`, 'Does LIT really work?', 'Quiz me on ict'], intent: 'coach_ict' };
  }
  async function bad() {
    const j = obj(await get('archive/index.json')), c = obj(j.counts), m = await LV.mill();
    const pick = ['ma', 'vwap', 'orderblock', 'rsi', 'smt', 'handexit'].map((id) => byId[id]).filter((l) => l && l.ok);
    return { text: [num(c.rejected) ? `Most things. Of ${num(c.runs).toLocaleString('en-US')} stored tests, ${c.rejected.toLocaleString('en-US')} were rejected and ${c.adopted} adopted.` : 'Most things we tried.', ...pick.map((l) => `${l.t}: ${l.ok.s}`), m ? m.t : '', 'That is normal. Finding out cheaply is the point of testing.'].filter(Boolean).join('\n'), say: num(c.rejected) ? `Most things. ${c.rejected.toLocaleString('en-US')} of ${c.runs.toLocaleString('en-US')} tests were rejected. Moving averages, V-WAP, order blocks and early exits all failed.` : 'Most things we tried failed.', from: asof('Research archive', j.built), links: [L('research/index.html', 'Open the research')], follow: ['Teach me about overfitting', 'Does LIT really work?', 'Quiz me'], intent: 'coach_bad' };
  }
  async function real(bot) {
    const list = bot ? [bot] : ['LIT', 'ATLAS'], out = []; let to = '', vis = null;
    for (const b of list) { const s = await spans(b); if (!s.h1 || !s.h2) continue; to = obj(s.to).backtest;
      out.push(`${b}: ${s.live ? `live ${usdS(s.live.net)} over ${plural(s.live.n, 'trade')} (${dn(s.live.from)} to ${dn(s.live.to)}). ` : 'no live trades on file. '}Backtest: ${usdS(s.h2.usd_mo)} a month since July, ${usdS(s.h1.usd_mo)} in Jan-Jun${s.old ? `, ${usdS(s.old.usd_mo)} in 2021-25` : ''}.`);
      if (!vis) vis = { kind: 'bars', title: `${b} backtest, $ a month`, unit: '$', data: { items: [['2021-25', s.old ? s.old.usd_mo : 0], ['Jan-Jun 2026', s.h1.usd_mo], ['Since July', s.h2.usd_mo]] }, from: asof('Backtest', to) }; }
    if (!out.length) return null;
    return { text: ['Not proven. The backtest is good in 2026 and much weaker in 2021-25.', ...out, 'The rules were tuned on 2026, so expect less than the backtest. The live trades are still few: that can be luck either way.'].join('\n'), say: 'Not proven yet. The backtest is good in 2026 and much weaker in the years before. The live trades are still too few to tell.', from: asof('Trades + strategy files', to), links: [L('trading/index.html', 'Open the strategies')], follow: ['Teach me about sample size', 'What does not work?', 'Explain the week'], visual: vis, intent: 'coach_real' };
  }

  /* ---------------------------------------------------------------------------------------------- live trades: the same signal on several accounts = one trade */
  async function liveTrades() {
    const [{ W }, L0] = await Promise.all([weeks(), liveRows()]), G = new Map();
    const put = (t) => { const k = `${t.day}|${t.bot}|${t.hm}`; const g = G.get(k); if (!g) { G.set(k, { ...t, accts: [t.acct], usd: t.usd || 0, rs: num(t.r) != null ? [t.r] : [] }); return; } if (g.src === 'week' && t.src !== 'week') return; if (g.accts.indexOf(t.acct) < 0) { g.accts.push(t.acct); g.usd += t.usd || 0; if (num(t.r) != null) g.rs.push(t.r); ['why', 'setup', 'saved'].forEach((q) => { if (!g[q] && t[q]) g[q] = t[q]; }); } };
    W.forEach((w) => arr(w.accounts).forEach((a) => arr(a.trades).forEach((t) => { if (isObj(t) && t.mode === 'live' && !HIDDEN.test(t.bot)) put({ day: t.day, bot: t.bot, hm: t.in_hm, xhm: t.out_hm, side: t.side, e: t.entry, sl: t.stop, tg: t.target, k: t.exit, usd: t.usd, r: t.r, acct: a.name, setup: t.setup, why: t.why, saved: t.be_saved, src: 'week', t: t.in_t }); })));
    const first = W.length ? W[W.length - 1].key : '9999';
    L0.forEach((t) => { if (String(t.day) < first) put({ day: t.day, bot: t.bot, hm: t.hm, xhm: t.xt ? hmOf(t.xt) : '', side: t.side, e: t.e, sl: t.s, tg: t.tg, k: t.k, usd: t.usd, r: t.r, acct: t.an || t.acct, setup: t.m, src: 'trades', t: t.t }); });
    const L1 = [...G.values()].map((g) => ({ ...g, r: g.rs.length ? g.rs.reduce((a, b) => a + b, 0) / g.rs.length : null })).sort((a, b) => b.t - a.t);
    return { G: L1, W };
  }
  const SET = { MACD: 'the MACD setup: a level was swept, the MACD refused to confirm the new extreme, and a 5-minute candle closed back', EMA: 'the EMA setup: a pullback to the 5-minute EMA 50 inside a London trend that swept a small swing, then a close back with the trend', 'S/R': 'the support / resistance setup: a level was swept in New York and taken back' };
  const setOf = (s) => { const k = Object.keys(SET).find((x) => String(s || '').toUpperCase().startsWith(x)); return k ? SET[k] : ''; };
  const same0 = (ex, won, lost) => (ex.r > 0.1 && won) || (Math.abs(ex.r) <= 0.1 && !lost && !won);
  const EXIT = { STOP: 'the stop was hit', BE: 'price came back to the breakeven stop', TARGET: 'the target was reached', CUT_T15: 'the 15-minute check closed it', T15: 'the 15-minute check closed it', CUT: 'an early-exit rule closed it', TIME: 'the time limit closed it', EOD: 'the day ended', FLAT: 'the day ended', 'HAND CLOSE': 'it was closed by hand, not by the bot', 'STOP (MOVED ': 'a stop that had been moved by hand was hit' };
  async function tradeText(g) {
    const rep = obj(await get(`nq/replay/${g.day}.json`)), ev = arr(rep.events).filter((e) => isObj(e) && e.bot === g.bot), sd = String(g.side).toLowerCase(), near = (e) => Math.abs((num(e.t) || 0) - (g.t || 0)) < 30 * 60;
    const ent = ev.find((e) => e.kind === 'entry' && e.side === sd && near(e)), ex = ent && ev.find((e) => e.kind === 'exit' && e.id === ent.id), st = ent ? ev.filter((e) => e.kind === 'step' && e.id === ent.id) : [];
    const dist = num(g.e) != null && num(g.sl) != null ? Math.abs(g.e - g.sl) : null, rr = dist && num(g.tg) != null ? Math.abs(g.tg - g.e) / dist : null, lost = g.usd < -5, won = g.usd > 5;
    const L0 = [`${g.bot} went ${sd} on ${dn(g.day)} at ${hm12(g.hm)} ET${g.xhm ? ` and was out at ${hm12(g.xhm)}` : ''}. ${usdS(g.usd, true)} ${g.accts.length > 1 ? `on ${g.accts.length} accounts` : `on ${g.accts[0]}`}.`];
    let why = '';
    if (g.bot === 'LIT') { const sw = st.find((e) => e.step === 2), id = st.find((e) => e.step === 3); why = sw ? `price ${clean(sw.text.replace(/: the sweep.*$/, ''), 110)}${id ? `, after ${(/(\d+) swings? taken/.exec(id.text) || [0, 'a few'])[1]} smaller swing(s) trapped early traders`.replace(/^(, after 1) smaller swing\(s\)/, '$1 smaller swing').replace('swing(s)', 'swings') : ''}, then closed back through` : 'a sweep of an obvious level, a trap before it, one strong candle and a close back'; }
    else why = setOf(g.setup) || setOf(ent && ent.member);
    if (why) L0.push(`Why it got in: ${why}.`);
    if (dist) L0.push(`The plan: risk ${pts(dist)} points (stop ${px(g.sl)})${rr ? ` to make ${pts(Math.abs(g.tg - g.e))} (target ${px(g.tg)}), ${rr.toFixed(1)} times the risk` : ''}.`);
    const rv = /Review: (.*)$/.exec(String(g.why || ''));
    L0.push(`Why it ended: ${EXIT[g.k] || 'it was closed'}${g.k === 'STOP' && num(g.r) != null ? `. That is ${g.r <= -0.9 && g.r >= -1.15 ? 'the planned loss, no more' : `${g.r.toFixed(1)}R`}` : ''}.${rv ? ' ' + clean(rv[1], 230) : ''}`);
    if (ex && num(ex.r) != null) { const same = (num(g.r) == null || Math.abs(ex.r - g.r) < 0.6) && ((ex.r < -0.1 && lost) || same0(ex, won, lost)); L0.push(same ? `The backtest took the same trade and got ${ex.r > 0 ? '+' : ''}${ex.r}R too. So this was the strategy at work, not a mistake.` : `The backtest got ${ex.r > 0 ? '+' : ''}${ex.r}R on the same trade, so the difference is ${/HAND|MOVED/.test(g.k) ? 'the hand on the exit' : 'in the fill or the exit'}.`); }
    const hand = /HAND|MOVED/.test(g.k), les = byId[hand ? 'handexit' : won ? 'expectancy' : g.k === 'BE' ? 'breakeven' : g.k === 'CUT_T15' ? 'check15' : g.k === 'STOP' ? 'streaks' : 'r'];
    L0.push(hand ? 'What it teaches: an exit by hand feels safe. In our tests of early exits, none beat the plan.' : won ? 'What it teaches: a few trades like this pay for the ordinary losses.' : g.k === 'BE' ? 'What it teaches: breakeven turns some losers into nothing, and some winners too.' : 'What it teaches: judge the entry against the rules, not against the result. One loss says nothing about the next trade.');
    return { text: L0.join('\n'), say: [L0[0], why ? `It got in because of ${g.bot === 'LIT' ? 'a sweep: ' + why : why}.` : '', L0.find((x) => /^Why it ended/.test(x)) || ''].filter(Boolean).join(' '), from: `${g.src === 'week' ? 'Week in review (live trades)' : 'Trades page (live)'}${rep.day ? ' + the PC replay' : ''} · ${dn(g.day)}`, links: [L('nq/index.html', 'Open the replay')], follow: [`Explain ${dn(g.day).replace(/^\S+ /, '')}`, `Teach me about ${short(les)}`, 'Quiz me'], intent: 'coach_trade', visual: g.xhm ? { kind: 'day', title: `${g.bot} ${sd}, ${dn(g.day)}`, unit: 'ET', data: { now: null, marks: [{ t: g.hm, label: `In at ${px(g.e)}` }, { t: g.xhm, label: `Out, ${usdS(g.usd, true)}` }] }, from: 'Week in review' } : null };
  }
  async function trade(q) {
    const n = N(q || ''), bot = botOf(n), d = pastDay(n, today()), { G } = await liveTrades(); if (!G.length) return gone('the live trades');
    let S = G.filter((g) => !bot || g.bot === bot); if (/ (losing|loss|loser|lose) /.test(n) && !d) S = S.filter((g) => g.usd < -5); if (/ (winning|win|winner) /.test(n) && !d) S = S.filter((g) => g.usd > 5); if (d) S = S.filter((g) => g.day === d);
    if (/ first /.test(n) && !d) S = S.slice(-1);
    if (/ (best|worst|biggest|largest) /.test(n) && !d) S = S.slice().sort((a, b) => (/ (worst|loss|loser) /.test(n) ? a.usd - b.usd : b.usd - a.usd));
    if (!S.length) { if (d) { const r = await day(d); if (r) return { ...r, text: `No live ${bot ? bot + ' ' : ''}trade on ${dn(d)}.\n${r.text}`, say: `No live ${bot ? bot + ' ' : ''}trade on ${dn(d)}. ${r.say}` }; } return { text: `No live trade like that on file${bot ? ` for ${bot}` : ''}.`, say: 'No live trade like that on file.', from: 'Week in review', follow: ['Explain my last trade'], intent: 'coach_trade' }; }
    if (d && S.length > 1) return day(d);
    return tradeText(S[0]);
  }
  const gone = (what) => ({ text: `I cannot read ${what} right now: the file did not load. Try again with signal.`, say: `I cannot read ${what} right now.`, from: 'not loaded', nodata: true, intent: 'coach_gone', follow: ['Teach me something', 'Quiz me'] });

  /* ---------------------------------------------------------------------------------------------- a day */
  async function day(d) {
    if (!YMD.test(d)) return null; const t = today(), wd = new Date(d + 'T12:00:00Z').getUTCDay();
    if (d > t) return { text: `${dn(d)} has not happened yet. I explain days that are done.`, say: 'That day has not happened yet.', from: 'The calendar', follow: ['Explain the week', 'Teach me something'], intent: 'coach_day' };
    if (wd === 6 || wd === 0) return { text: `${dn(d)} was a ${wd ? 'Saturday' : 'Sunday'}: no NQ session${wd ? '' : ' until 6:00 PM ET, and that counts as Monday'}.`, say: 'The market was closed that day.', from: 'CME hours', follow: [`Explain ${dn(plus(d, wd ? -1 : -2)).replace(/^\S+ /, '')}`, 'Explain the week'], intent: 'coach_day' };
    const [{ G }, rep, tr, A, B, WR] = await Promise.all([liveTrades(), d >= '2026-11-23' ? get(`nq/replay/${d}.json`) : null, d >= '2026-01-01' ? get(`nq/trainer/${d.slice(0, 7)}.json`) : null, get('nq/strats/lit.json'), get('nq/strats/atlas.json'), weeks()]);
    const mine = G.filter((g) => g.day === d).sort((a, b) => a.t - b.t), wdr = WR.W.map((w) => arr(w.days).find((x) => x.d === d)).find(Boolean), total = wdr && num(wdr.usd) != null && mine.length ? wdr.usd : mine.reduce((a, g) => a + g.usd, 0);
    const bt = [['LIT', A], ['ATLAS', B]].flatMap(([b, j]) => trades(obj(j), 'backtest').filter((x) => x.day === d).map((x) => ({ ...x, bot: b }))).sort((a, b) => a.t - b.t), marks = [], out = [];
    if (mine.length) { out.push(`${dn(d)}: ${usdS(total, true)} live over all accounts, ${mine.length === 1 ? 'one signal' : `${mine.length} signals`}.`); mine.forEach((g) => { out.push(`${g.bot} ${String(g.side).toLowerCase()} at ${hm12(g.hm)}: ${usdS(g.usd, true)} on ${plural(g.accts.length, 'account')}, ${EXIT[g.k] || 'closed'}.`); marks.push({ t: g.hm, label: `${g.bot} ${usdS(g.usd, true)}` }); }); }
    else out.push(`${dn(d)}: no live trade.`);
    const raw = arr(obj(rep).bars).filter((x) => Array.isArray(x) && x.length > 4), md = raw.map((x) => x[2] - x[3]).sort((a, b) => a - b)[raw.length >> 1] || 1, bars = raw.map((x) => (x[2] - x[3] > md * 15 && x[2] - x[3] > 4 * Math.abs(x[4] - x[1]) ? [x[0], x[1], Math.max(x[1], x[4]), Math.min(x[1], x[4]), x[4]] : x)), at = (b) => { const h = hmOf(b[0]); return `${hm12(h)}${etDay(b[0] * 1000) < d ? ' the evening before' : ''}`; }, S = obj(obj(obj(tr).sessions)[d]);
    if (bars.length > 60) { const hi = Math.max(...bars.map((x) => x[2])), lo = Math.min(...bars.map((x) => x[3])), op = bars[0][1], cl = bars[bars.length - 1][4], mv = cl - op, hb = bars.find((x) => x[2] === hi), lb = bars.find((x) => x[3] === lo), rng = hi - lo, eff = Math.abs(mv) / rng; out.push(`NQ: a ${pts(rng)}-point range. Low at ${at(lb)}, high at ${at(hb)}, and it ended ${pts(Math.abs(mv))} ${mv >= 0 ? 'higher' : 'lower'}. ${eff > 0.6 ? 'Mostly one direction.' : eff < 0.25 ? 'A lot of travel, little progress.' : 'Two-way, with a lean.'}`); }
    else if (arr(S.h).length && num(S.b) != null) { const hi = Math.max(...S.h), lo = Math.min(...S.l), k = num(obj(tr).tick) || 0.25, i0 = S.o[0], c1 = S.c[S.c.length - 1]; out.push(`NQ: a ${pts((hi - lo) * k)}-point range from midnight to the close, ending ${pts(Math.abs(c1 - i0) * k)} ${c1 >= i0 ? 'higher' : 'lower'}.`); }
    const su = arr(obj(rep).events).filter((e) => isObj(e) && e.kind === 'setup' && e.bot === 'LIT'); if (su.length) { const c = {}; su.forEach((e) => { const w = (/stopped: ([^;]+)/.exec(e.text) || [])[1]; if (w) c[w] = (c[w] || 0) + 1; }); const k = Object.keys(c).sort((a, b) => c[b] - c[a]); out.push(`LIT looked at ${plural(su.length, 'more setup')} and passed: ${k.slice(0, 3).map((x) => `${x} (${c[x]})`).join(', ')}.`); }
    if (bt.length) { out.push(`Backtest that day: ${bt.map((x) => `${x.bot} ${String(x.side).toLowerCase()} ${num(x.r) != null ? `${x.r > 0 ? '+' : ''}${x.r.toFixed(1)}R` : ''}`.trim()).join(', ')}.${!mine.length && bt.length ? ' Not money made.' : ''}`); if (!mine.length) bt.forEach((x) => marks.push({ t: hmOf(x.t), label: `${x.bot} backtest ${x.r > 0 ? '+' : ''}${num(x.r) != null ? x.r.toFixed(1) : '?'}R` })); }
    const end = [obj(obj(A).data_to).backtest, obj(obj(B).data_to).backtest].filter((x) => YMD.test(x)).sort().pop() || '';
    if (/-(12-25|01-01)$/.test(d)) return { text: `${dn(d)} was a holiday: NQ was closed.`, say: 'The market was closed for the holiday.', from: 'CME hours', follow: ['Explain my last trade', 'Explain the week'], intent: 'coach_day' };
    if (out.length === 1 && !mine.length && end && d > end) return { text: `${dn(d)}: no live trade on file. My price and backtest files end ${dn(end)}, so I cannot say what the day looked like.`, say: `No live trade on file, and my files end ${dn(end)}.`, from: `Strategy files · to ${dn(end)}`, links: [], follow: [`Explain ${dn(end).replace(/^\S+ /, '')}`, 'Explain the week'], intent: 'coach_day' };
    if (out.length === 1 && !mine.length) { if (!A && !B && !rep) return gone('that day'); if (d < '2021-10-19') return { text: `My files start in October 2021, so I have nothing for ${dn(d)}.`, say: 'My files start in October 2021.', from: 'Strategy files', intent: 'coach_day', follow: ['Explain my last trade'] }; out[0] = `${dn(d)}: no live trade, and the backtest had none either. No setup is a normal day.`; }
    if (mine.length) out.push(total < -5 ? (mine.every((g) => g.k === 'STOP') ? 'Every loss ended at its planned stop. Costly, but by the rules.' : 'Look at how each one ended, not only at the total.') : total > 5 ? 'A good day. It is still one day.' : 'About flat: breakeven did its job.');
    return { text: out.join('\n'), say: out.slice(0, mine.length ? 2 : 1).concat(out.find((x) => /^NQ:/.test(x)) || []).join(' '), from: `${rep ? 'The PC replay' : 'Strategy files'}${mine.length ? ' + live trades' : ''} · ${dn(d)}`, links: [L('nq/index.html', 'Open the replay')], follow: [mine.length ? `Explain the trade on ${dn(d).replace(/^\S+ /, '')}` : 'Explain my last trade', 'Explain the week', 'Quiz me'], intent: 'coach_day', visual: marks.length ? { kind: 'day', title: dn(d), unit: 'ET', data: { now: null, marks: marks.slice(0, 6) }, from: 'Replay + live trades' } : null };
  }
  async function week(last) {
    const { W } = await weeks(), w = W[last && W[0] && W[0].current ? 1 : 0]; if (!w) return gone('the week'); const T = obj(w.totals), rj = arr(obj(w.rejected).why), { G } = await liveTrades(), days = arr(w.days).filter(isObj), mine = G.filter((g) => days.some((x) => x.d === g.day)), all = arr(w.accounts).flatMap((a) => arr(a.trades)).filter((t) => t.mode === 'live'), stops = all.filter((t) => t.exit === 'STOP').length;
    const out = [`${w.label}: ${usdS(T.usd, true)} live. ${plural(num(T.n) || 0, 'trade')} across the accounts, from ${plural(mine.length, 'signal')}: ${T.wins || 0} won, ${T.losses || 0} lost${T.flat ? `, ${T.flat} flat` : ''}.`];
    if (T.n && mine.length && T.n > mine.length) out.push(`The same signal runs on several accounts. So ${mine.length === 1 ? 'one idea' : `${mine.length} ideas`} made ${T.n} results: they win and lose together.`);
    if (stops && T.losses) out.push(`${stops} of the ${plural(T.losses, 'loss')}es were a planned stop.`.replace('losss', 'loss').replace('1 losses', '1 loss'));
    if (num(T.be_saved) > 0) out.push(`Breakeven stops saved about ${usd(T.be_saved)}.`);
    if (rj.length) out.push(`LIT passed on ${plural(num(obj(w.rejected).replay_n) || 0, 'setup')}. Top reason: ${rj[0].why} (${rj[0].n}).`);
    if (num(T.missed)) out.push(`The backtest had ${T.twin_trades} trades on these accounts and ${T.missed} were not taken live. So the live result and the backtest are not the same thing yet.`);
    out.push('What it teaches: a handful of signals is too few to judge a strategy, good week or bad.');
    return { text: out.join('\n'), say: out.slice(0, 2).join(' '), from: `Week in review · ${w.label}`, links: [L('nq/index.html', 'Open NQ')], follow: ['Explain my last trade', 'Teach me about sample size', 'Quiz me'], intent: 'coach_week', visual: { kind: 'week', title: w.label, unit: '$', data: { days: days.map((x) => ({ d: x.d, v: num(x.usd) || 0, label: x.dow })) }, from: 'Week in review' } };
  }

  /* ---------------------------------------------------------------------------------------------- a level */
  const FAM = { 'stop pool': 'Stops tend to pile up there, so price has a reason to visit.', 'volume profile': 'It comes from where volume traded: prices the market agreed on, or rushed through.', vwap: 'It comes from the average price paid, which funds use to grade their fills.', auction: 'It is an edge of the last session\'s auction.' };
  const KIND = { PDH: 'pdh', PDL: 'pdh' };
  async function level(p) {
    const j = await get('nq/hubs/liquidity.json'), Ls = arr(obj(j).levels).filter((x) => isObj(x) && num(x.price) != null); if (!Ls.length) return gone('the level map');
    const s = Ls.slice().sort((a, b) => Math.abs(a.price - p) - Math.abs(b.price - p)), x = s[0], off = Math.abs(x.price - p), src = asof('Liquidity map', j.asof), links = [L('renaissance/hubs/liquidity.html', 'Open the level map')];
    if (off > 6) { const up = Ls.filter((q) => q.price > p).sort((a, b) => a.price - b.price)[0], dw = Ls.filter((q) => q.price < p).sort((a, b) => b.price - a.price)[0]; return { text: `${px(p)} is not a level on my map.\n${[up ? `Nearest above: ${px(up.price)} (${up.name}).` : '', dw ? `Nearest below: ${px(dw.price)} (${dw.name}).` : ''].filter(Boolean).join(' ')}`, say: `${px(p)} is not a level on my map. The nearest is ${px(x.price)}, ${x.name}.`, from: src, links, follow: [`Explain ${px(x.price)}`, 'Teach me about levels'], intent: 'coach_level' }; }
    const rr = num(obj(obj(j.periods).all).rej_rate);
    return { text: [`${px(x.price)} is the ${String(x.name).replace(/^the /, '')}, ${pts(Math.abs(x.dist))} points ${x.side} the last close on file (${px(j.price)}).`, FAM[x.family] || '', `Chance it gets touched next session: ${pct(x.p_touch)}. Distance alone says ${pct(x.p_touch_dist_only)}.`, `If touched, it bounces first about ${pct(x.p_reject)} of the time${rr ? ` (all levels: ${pct(rr)})` : ''}. Close to a coin flip, so it is a place to watch, not a reason to act.`].filter(Boolean).join('\n'), say: `${px(x.price)} is the ${x.name}. About ${pct(x.p_touch)} likely to be touched next session, and a bounce there is close to a coin flip.`, from: src, links, follow: ['Teach me about levels', 'Explain the levels', 'Quiz me'], intent: 'coach_level', visual: { kind: 'gauge', title: `${px(x.price)} touched next session`, unit: '%', data: { value: Math.round(x.p_touch * 100), min: 0, max: 100, words: x.name }, from: src } };
  }
  async function levels() {
    const j = await get('nq/hubs/liquidity.json'), Ls = arr(obj(j).levels).filter((x) => isObj(x) && num(x.price) != null && num(x.p_touch) != null); if (!Ls.length) return gone('the level map');
    const far = (sd) => { const a = Ls.filter((x) => x.side === sd).sort((a1, b) => Math.abs(a1.dist) - Math.abs(b.dist)); return [a[0], a.slice(1).find((x) => Math.abs(x.dist) > 150)].filter(Boolean); }, row = (x) => `${px(x.price)}, ${x.name}: ${pct(x.p_touch)} to be touched`, u = far('above'), d = far('below'), rr = num(obj(obj(j.periods).all).rej_rate);
    return { text: [`From the last close on file, ${px(j.price)}:`, ...u.map((x) => 'Above: ' + row(x)), ...d.map((x) => 'Below: ' + row(x)), `Near levels get touched most, simply because they are near.${rr ? ` A first touch bounces ${pct(rr)} of the time: a coin flip.` : ''}`].join('\n'), say: `Above, ${u.length ? px(u[0].price) + ', ' + u[0].name : 'nothing near'}. Below, ${d.length ? px(d[0].price) + ', ' + d[0].name : 'nothing near'}. A bounce at a level is about a coin flip.`, from: asof('Liquidity map', j.asof), links: [L('renaissance/hubs/liquidity.html', 'Open the level map')], follow: ['Teach me about levels', 'What is VWAP?', 'Quiz me'], intent: 'coach_levels', visual: { kind: 'bars', title: 'Chance to be touched next session', unit: '%', data: { items: u.concat(d).map((x) => [`${px(x.price)}`, Math.round(x.p_touch * 100)]) }, from: asof('Liquidity map', j.asof) } };
  }

  /* ---------------------------------------------------------------------------------------------- a real example */
  async function example(l) {
    const s = load(); l = l || byId[obj(s.last).id]; if (!l) return null;
    if (l.tr === 'bot') {
      for (const m of [0, 1, 2]) { const dt = new Date(today().slice(0, 7) + '-15T12:00:00Z'); dt.setUTCMonth(dt.getUTCMonth() - m); const j = obj(await get(`nq/trainer/${dt.toISOString().slice(0, 7)}.json`)), S = obj(j.sessions), ds = Object.keys(S).filter((d) => arr(S[d].lit).length).sort().reverse();
        const d = l.id === 'breakeven' ? ds.find((x) => S[x].lit[0].exit === 'BE') : l.id === 'check15' ? ds.find((x) => S[x].lit[0].exit === 'CUT_T15') : l.id === 'target' ? ds.find((x) => /TARGET|TP/.test(S[x].lit[0].exit)) : ds[0]; if (!d) continue;
        const t = S[d].lit[0], w = (re) => arr(t.why).find((x) => re.test(x)), sd = t.side === 'L' ? 'long' : 'short', dist = Math.abs(t.entry - t.stop);
        const body = { sweep: w(/^Swept/), liquidity: w(/^Swept/), inducement: w(/^Inducement/), displacement: w(/^Displacement/), cisd: w(/^Displacement/), stop: `The sweep went to ${px(t.sweep)}. The stop went 1 tick past it: ${px(t.stop)}, which is ${pts(dist)} points of risk`, target: `Target ${px(t.target)}, ${t.rr} times the risk`, entry: `In at ${px(t.entry)}, ${t.hm} ET, after the 1-minute shift` }[l.id];
        return { text: [`A real setup from the backtest: ${dn(d)}, LIT ${sd} at ${hm12(t.hm)}.`, body ? clean(body, 240) + '.' : '', `It went ${t.best} at best, then ended: ${String(t.result).replace(/ after \d+ 1m bars?/, '').replace(/^BE/, 'breakeven').replace(/^STOP/, 'stop').replace(/^CUT/, 'cut')}.`, 'Backtest, not money made.'].filter(Boolean).join('\n'), say: `${dn(d)}, LIT ${sd}. ${body ? clean(body, 160) : ''}`, from: `LIT backtest (TradingView NQ1!) · ${dn(d)}`, links: [L('jarvis/coach/index.html#' + l.id, 'See it on the chart')], follow: ['Quiz me on it', 'Teach me another one'], intent: 'coach_example', lesson: l.id }; }
    }
    const v = await live(l); if (v) return { text: `${v.t}`, say: v.t, from: v.f, links: [L('jarvis/coach/index.html#' + l.id, 'Open the lesson')], follow: ['Quiz me on it', 'Teach me another one'], visual: v.v || null, intent: 'coach_example', lesson: l.id };
    return { text: `${l.q[0].q}\n${l.q[0].a}. ${l.q[0].x}`, say: `${l.q[0].a}. ${l.q[0].x}`, from: l.src === G0 ? 'General trading knowledge' : l.src, links: [PAGE()], follow: ['Quiz me on it', 'Teach me another one'], intent: 'coach_example', lesson: l.id };
  }
  function simpler() { if (prev) return { text: prev.short, say: prev.short, from: prev.from, links: prev.links, follow: ['Quiz me', 'Teach me something'], intent: 'coach_simpler' }; const s = load(), l = byId[obj(s.last).id]; if (!l) return null; return { text: `${l.d}\nIn one line: ${low((/^.{40,}?[a-z0-9%)][.](?= |$)/.exec(l.b[0]) || [l.b[0]])[0])}`, say: l.d, from: l.src === G0 ? 'General trading knowledge' : l.src, links: [L('jarvis/coach/index.html#' + l.id, 'Open the lesson')], follow: ['Give me an example', 'Quiz me on it'], intent: 'coach_simpler', lesson: l.id }; }

  /* ---------------------------------------------------------------------------------------------- the quiz */
  /** questions from real setups of the replay: what did LIT do, and why? The answer is the replay's own line. */
  async function setupCards(max) {
    const idx = obj(await get('nq/replay/index.json')), ds = arr(idx.days).filter((x) => isObj(x) && num(x.setups)).map((x) => x.day).sort().reverse().slice(0, 4), out = [];
    const RULE = { 'sweep too shallow': ['No, the sweep is too small', 'It needs half an ATR past the level.'], 'displacement too small': ['No, the turn is too weak', 'One candle body must reach 0.8 ATR.'] };
    for (const d of ds) { const r = obj(await get(`nq/replay/${d}.json`)); arr(r.events).forEach((e) => { const m = isObj(e) && e.kind === 'setup' && /^(long|short) setup \(sweep ([\d.]+) ATR, displacement ([\d.]+) ATR\) stopped: (sweep too shallow|displacement too small)/.exec(e.text); if (!m) return; const sh = +m[2] < 0.5, wk = +m[3] < 0.8; if (sh === wk) return; if ((m[4] === 'sweep too shallow') !== sh) return;
      out.push({ id: `real.${d}.${e.hm}`, l: sh ? 'sweep' : 'displacement', q: `Real setup, ${dn(d)} ${hm12(e.hm)}: price swept a ${m[1] === 'long' ? 'low' : 'high'} by ${m[2]} ATR, and the strongest candle after it was ${m[3]} ATR. Does LIT take it?`, a: RULE[m[4]][0], w: ['Yes, it has everything', RULE[sh ? 'displacement too small' : 'sweep too shallow'][0]], x: RULE[m[4]][1] }); }); }
    const yes = [];                                                             // and the ones he did take, from the 2026 backtest
    for (const m of [today().slice(0, 7), plus(today().slice(0, 7) + '-01', -5).slice(0, 7)]) { const S = obj(obj(await get(`nq/trainer/${m}.json`)).sessions); Object.keys(S).sort().reverse().forEach((d) => arr(S[d].lit).forEach((t) => { const w = arr(t.why).join(' | '), a = /([\d.]+) ATR past the level/.exec(w), b = /body ([\d.]+) ATR/.exec(w); if (yes.length > 5 || !a || !b || +a[1] < 0.5 || +b[1] < 0.8 || !/Inducement taken/.test(w)) return;
      yes.push({ id: `real.${d}.${t.hm}`, l: 'entry', q: `Real setup, ${dn(d)} ${hm12(t.hm)}: price swept a ${t.side === 'L' ? 'low' : 'high'} by ${(+a[1]).toFixed(1)} ATR, a trap came first, and the strongest candle after it was ${(+b[1]).toFixed(1)} ATR. Does LIT take it?`, a: 'Yes, it has everything', w: ['No, the sweep is too small', 'No, the turn is too weak'], x: `It took it, and ended at ${{ STOP: 'the stop. A good setup can still lose', BE: 'breakeven', TARGET: 'the target' }[t.exit] || 'an early exit'} (backtest).` }); })); }
    const s0 = today() + load().nq, no = shuffle(out, s0), n = Math.min(yes.length, Math.round(max * 0.4)); return max === 1 ? shuffle(no.slice(0, 2).concat(shuffle(yes, s0).slice(0, 1)), s0).slice(0, 1) : shuffle(no.slice(0, max - n).concat(shuffle(yes, s0).slice(0, n)), s0);
  }
  const toItem = (id) => { const c = cardOf(id); return c ? { id, l: c.l.id, q: c.q.q, a: c.q.a, w: c.q.w, x: c.q.x } : null; };
  async function build(s, j) {
    const seen = new Set(), out = [], add = (id) => { if (seen.has(id) || out.length >= 5) return; const it = toItem(id); if (it) { seen.add(id); out.push(it); } }, both = (l) => l.q.forEach((_, i) => add(cardId(l, i)));
    let l = j && j.l; if (!l && j && j.on === 'last') l = byId[obj(s.last).id];
    if (l) { both(l); return { items: out, topic: l.t }; }
    if (j && j.on === 'setups') { const r = await setupCards(5); if (r.length >= 3) return { items: r, topic: 'Real setups' }; }
    if (j && j.tr) { shuffle(LESSONS.filter((x) => x.tr === j.tr).flatMap((x) => x.q.map((_, i) => cardId(x, i))), today() + s.days.length + Object.keys(s.c).length).sort((a, b) => (s.c[a] ? 1 : 0) - (s.c[b] ? 1 : 0)).forEach(add); return { items: out, topic: TRACKS[j.tr] }; }
    due(s).slice(0, 3).forEach(add);
    const t = todays(s); if (s.done[t.id]) both(t); const recent = Object.keys(s.done).sort((a, b) => (s.done[a] < s.done[b] ? 1 : -1)); recent.forEach((id) => { if (out.length < 4 && byId[id]) byId[id].q.forEach((_, i) => { if (!s.c[cardId(byId[id], i)]) add(cardId(byId[id], i)); }); });
    const rl = await setupCards(1); COURSE.forEach((id) => { if (out.length < (rl.length ? 4 : 5) && !s.c[cardId(byId[id], 0)]) add(cardId(byId[id], 0)); });
    if (rl.length && out.length < 5) out.push(rl[0]);
    if (out.length < 5) Object.keys(s.c).sort((a, b) => (s.c[a].due < s.c[b].due ? -1 : 1)).forEach(add);
    return { items: out, topic: '' };
  }
  const card = (it, seed) => ({ id: it.id, l: it.l, q: it.q, x: it.x, o: shuffle([it.a, ...it.w.slice().sort((a, b) => b.length - a.length).slice(0, 2)], it.id + seed), a: it.a });
  const LT = 'ABCD', put = (it) => it.o.map((x, i) => `${LT[i]}. ${x}`).join('\n'), sayQ = (it) => `${it.q} ${it.o.map((x, i) => `${LT[i]}: ${x}.`).join(' ')}`;
  const chips = (it) => it.o.map((_, i) => LT[i]).slice(0, 3);
  let paused = false;
  const open = (s) => { const q = (s || load()).quiz; return isObj(q) && arr(q.items)[q.k] && now() - (num(q.at) || 0) < 12 * 36e5 && num(q.at) <= now() + 6e4 ? q : null; };
  const isPaused = (q) => paused || q.paused === true || now() - q.at > 20 * 6e4;
  function pause() { paused = true; try { const s = load(); if (s.quiz && !s.quiz.paused) { s.quiz.paused = true; save(s); } } catch (_) { /* this visit */ } }
  async function start(j) {
    const s = load(), b = await build(s, j); if (!b.items.length) return null; const seed = today() + (num(s.nq) || 0); s.nq = (num(s.nq) || 0) + 1;
    s.quiz = { at: now(), k: 0, right: 0, n: b.items.length, topic: b.topic, items: b.items.map((it) => card(it, seed)), miss: [] }; if (b.items.length && byId[b.items[0].l]) s.last = { k: 'quiz', id: b.items[0].l, at: now() }; paused = false; save(s); const it = s.quiz.items[0];
    return { text: `Quiz${b.topic ? ': ' + low(b.topic) : ''}, ${plural(b.items.length, 'question')}. Answer with a letter, or in your own words.\n1. ${it.q}\n${put(it)}`, say: `${plural(b.items.length, 'question')}. ${sayQ(it)}`, from: 'Your coach', links: [L('jarvis/coach/index.html#quiz', 'Do it on the page')], follow: chips(it), intent: 'coach_quiz', private: true, quiz: { k: 0, n: b.items.length, q: it.q, o: it.o } };
  }
  function repeat(q) { paused = false; const s = load(); s.quiz.at = now(); s.quiz.paused = false; save(s); const it = q.items[q.k]; return { text: `Question ${q.k + 1} of ${q.items.length}.\n${it.q}\n${put(it)}`, say: sayQ(it), from: 'Your coach', links: [], follow: chips(it), intent: 'coach_quiz', private: true, quiz: { k: q.k, n: q.items.length, q: it.q, o: it.o } }; }
  function hint(q) { const it = q.items[q.k], bad1 = it.o.map((x, i) => [x, i]).filter((x) => x[0] !== it.a).slice(0, Math.max(1, it.o.length - 2)).map((x) => LT[x[1]]); const s = load(); s.quiz.at = now(); s.quiz.paused = false; paused = false; save(s); return { text: `Not ${bad1.join(' and not ')}.\n${it.q}\n${it.o.map((x, i) => [x, i]).filter((x) => bad1.indexOf(LT[x[1]]) < 0).map((x) => `${LT[x[1]]}. ${x[0]}`).join('\n')}`, say: `It is not ${bad1.join(' and not ')}.`, from: 'Your coach', links: [], follow: chips(it), intent: 'coach_quiz', private: true }; }
  function finish(s, lead, early) {
    const q = s.quiz, done = early ? q.k : q.items.length, again = q.miss.length; s.quiz = null; paused = false; if (done) mark(s); save(s); const st = streak(s), nx = Object.keys(s.c).map((id) => s.c[id].due).filter((d) => d > today()).sort()[0];
    const sc = done ? `${q.right} of ${done} right.` : 'Quiz stopped.', w = !done ? '' : again ? `Coming back tomorrow: ${[...new Set(q.miss.map((id) => (byId[id] || {}).t).filter(Boolean))].map(low).join(', ')}.` : done >= q.items.length ? `All right. ${nx ? `The next review is ${dn(nx)}.` : ''}`.trim() : '';
    return { text: [lead, sc, w, st > 1 ? `${st} days in a row.` : ''].filter(Boolean).join('\n'), say: [lead, sc, w].filter(Boolean).join(' '), from: 'Your coach, saved on this phone only', links: [PAGE()], follow: again ? [`Teach me about ${short(byId[q.miss[0]])}`, 'Quiz me again', 'My progress'] : ['Teach me something', 'Quiz me on setups', 'My progress'], intent: 'coach_score', private: true, score: { right: q.right, n: done } };
  }
  function answer(q0, i) {                                                     // i = the option, -1 = he does not know
    const s = load(), q = s.quiz, it = q.items[q.k], ok = i >= 0 && it.o[i] === it.a; paused = false; q.paused = false; q.at = now(); if (cardOf(it.id)) grade(s, it.id, ok); if (ok) q.right++; else q.miss.push(it.l); mark(s); q.k++; s.last = { k: 'quiz', id: it.l, at: now() };
    const lead = ok ? `Right. ${it.x}` : `${i < 0 ? 'It is' : 'Not quite. It is'} ${LT[it.o.indexOf(it.a)]}: ${it.a}. ${it.x}`;
    if (q.k >= q.items.length) return finish(s, lead); save(s); const n = q.items[q.k];
    return { text: `${lead}\n${q.k + 1}. ${n.q}\n${put(n)}`, say: `${lead} Next. ${sayQ(n)}`, from: 'Your coach', links: [], follow: chips(n), intent: 'coach_quiz', private: true, right: ok, quiz: { k: q.k, n: q.items.length, q: n.q, o: n.o } };
  }
  function progress() {
    const s = load(), D = Object.keys(s.done).filter((id) => byId[id]), C = Object.keys(s.c).filter(cardOf), n = C.reduce((a, id) => a + s.c[id].n, 0), ok = C.reduce((a, id) => a + s.c[id].ok, 0), du = due(s).length, weak = C.filter((id) => s.c[id].b === 0 && s.c[id].bad).sort((a, b) => s.c[b].bad - s.c[a].bad).slice(0, 3).map((id) => low(cardOf(id).l.t)), st = streak(s);
    if (!D.length && !n) return { text: `Nothing yet. There are ${LESSONS.length} short lessons, and one takes about 3 minutes.\nSay "teach me something" to start.`, say: 'Nothing yet. Say teach me something to start.', from: 'Your coach, saved on this phone only', links: [PAGE()], follow: ['Teach me something', 'Quiz me'], intent: 'coach_progress', private: true };
    return { text: [`${D.length} of ${LESSONS.length} lessons done${n ? `, ${ok} of ${n} answers right (${pct(ok / n)})` : ''}.`, st ? `${plural(st, 'day')} in a row.` : '', weak.length ? `Shaky: ${[...new Set(weak)].join(', ')}.` : '', du ? `${plural(du, 'card')} due now. Say "quiz me".` : `Nothing due today. Next lesson: ${low(upNext(s).t)}.`].filter(Boolean).join('\n'), say: `${D.length} of ${LESSONS.length} lessons done.${n ? ` ${ok} of ${n} answers right.` : ''}${du ? ` ${du} due now.` : ''}`, from: 'Your coach, saved on this phone only', links: [PAGE()], follow: [du ? 'Quiz me' : 'Teach me something', 'Quiz me on setups'], intent: 'coach_progress', private: true, visual: { kind: 'compare', title: 'Lessons done', unit: '', data: { items: Object.keys(TRACKS).map((k) => ({ name: TRACKS[k], value: D.filter((id) => byId[id].tr === k).length, max: LESSONS.filter((l) => l.tr === k).length })) }, from: 'This phone' } };
  }
  const topics = () => ({ text: Object.keys(TRACKS).map((k) => `${TRACKS[k]}: ${LESSONS.filter((l) => l.tr === k).map((l) => low(l.t).replace(/^the /, '')).join(', ')}.`).join('\n'), say: `${LESSONS.length} lessons in ${Object.keys(TRACKS).length} groups: ${Object.values(TRACKS).map(low).join(', ')}.`, from: 'Your coach', links: [PAGE()], follow: ['Teach me something', 'Quiz me', 'My progress'], intent: 'coach_topics' });
  async function nextUp() { const [A, B] = await Promise.all([spans('LIT'), spans('ATLAS')]), rec = A.live && B.live ? `Your live record so far: ATLAS ${usdS(B.live.net)} over ${plural(B.live.n, 'trade')}, LIT ${usdS(A.live.net)} over ${A.live.n}.` : ''; const s = load(), du = due(s).length, l = upNext(s); save(s); return { text: [du ? `First the ${plural(du, 'card')} due today: say "quiz me".` : 'No cards are due.', `Next lesson: ${low(l.t)}. ${l.d}`, rec, 'Say "teach me something" and I start it.'].filter(Boolean).join('\n'), say: `${du ? `You have ${plural(du, 'card')} due. ` : ''}Next lesson: ${low(l.t)}.`, from: 'Your coach, saved on this phone only', links: [PAGE()], follow: [du ? 'Quiz me' : 'Teach me something', 'My progress'], intent: 'coach_next', private: true }; }

  /* ---------------------------------------------------------------------------------------------- match + ask */
  let prev = null;                                                             // his last answer that was no lesson (a trade, a day, a level): "simpler" = its short version
  const lastOk = (s) => (prev && now() - prev.at < 10 * 6e4 && !paused) || isObj(s.last) && byId[s.last.id] && now() - s.last.at < 10 * 6e4 && !paused;
  /** what the coach would do with a sentence: { k: ... } or null. While his quiz is open its answers come first; a different question pauses it. */
  function plan(text) {
    const n = N(text), s = load(), q = open(s), j = job(text);
    if (q) {
      const p = isPaused(q);
      if (!p && RX.stop.test(n)) return { k: 'end' }; if (p && RX.stop.test(n) && / (quiz|test) /.test(n)) return { k: 'end' };
      if (RX.cont.test(n) && (!p || / (quiz|test|question) /.test(n))) return { k: 'repeat' };
      if (j) return j;
      if (!p && RX.hint.test(n)) return { k: 'hint' }; if (!p && RX.idk.test(n)) return { k: 'answer', i: -1 };
      const i = pickOf(text, q.items[q.k].o, p); if (i >= 0) return { k: 'answer', i };
      return { k: 'away' };
    }
    if (j) return j;
    if (RX.cont.test(n) && / (quiz|test) /.test(n)) return { k: 'quiz' };
    if (RX.stop.test(n) && / quiz /.test(n)) return { k: 'noquiz' };
    if (lastOk(s)) { if (RX.simpler.test(n)) return { k: 'simpler' }; if (!prev && RX.example.test(n)) return { k: 'example' }; if (!prev && RX.more.test(n) && s.last.k === 'lesson') return { k: 'more' }; }
    return null;
  }
  function match(text) { try { const p = plan(text); if (!p || p.k === 'away') { if (p) pause(); if (N(text).trim()) { prev = null; const s = load(); if (s.last && !p) { s.last = null; save(s); } } return false; } return true; } catch (_) { return false; } }
  const shortOf = (r) => { const L = r.text.split('\n'), T = r.intent === 'coach_trade' ? [L[0], (L.find((x) => /^Why it ended/.test(x)) || '').replace(/^(Why it ended: [^.]*\.).*$/, '$1'), /same trade and got .* too/.test(r.text) ? 'The backtest did the same.' : ''] : [L[0], L[L.length - 1]]; return [...new Set(T.filter(Boolean))].join('\n'); };
  async function ask(text) {
    let p; try { p = plan(text); } catch (_) { p = null; } if (!p) return null; if (p.k === 'away') { pause(); return null; }
    const s = load(), q = open(s); if (q && !/^(end|repeat|hint|answer|quiz)$/.test(p.k)) pause();
    const r = await doIt(p, text); if (r && p.k !== 'simpler') prev = /^coach_(trade|day|week|level|levels|real|bad|ict|idea)$/.test(r.intent) ? { at: now(), short: shortOf(r), from: r.from, links: r.links } : null; if (r && q && !/^(end|repeat|hint|answer|quiz)$/.test(p.k)) { r.text += '\nYour quiz is waiting: say "continue the quiz".'; r.follow = ['Continue the quiz'].concat(arr(r.follow)).slice(0, 3); }
    return r;
  }
  async function doIt(p, text) {
    const s = load();
    switch (p.k) {
      case 'end': return finish(s, '', true);
      case 'noquiz': return { text: 'No quiz is open.', say: 'No quiz is open.', from: 'Your coach', links: [], follow: ['Quiz me', 'Teach me something'], intent: 'coach_quiz' };
      case 'repeat': return repeat(s.quiz);
      case 'hint': return hint(s.quiz);
      case 'answer': return answer(s.quiz, p.i);
      case 'quiz': { const r = await start(p); return r; }
      case 'lesson': { const l = p.tr ? todays(s, p.tr) : upNext(s); save(s); return lesson(l); }
      case 'more': return lesson(nextOne(s));
      case 'lesson1': return lesson(p.l);
      case 'what': return lesson(p.l, 'what', p.w);
      case 'works': return works(p.l);
      case 'idea': return idea(p.s);
      case 'ict': return ict();
      case 'wr': return goodRate(p.p);
      case 'bad': return bad();
      case 'real': return real(p.bot);
      case 'trade': return trade(text);
      case 'day': return day(pastDay(text, today()));
      case 'week': return week(p.last);
      case 'level': return level(p.p);
      case 'levels': return levels();
      case 'example': return example();
      case 'simpler': return simpler();
      case 'progress': return progress();
      case 'next': return nextUp();
      case 'topics': return topics();
      default: return null;
    }
  }

  /* ---------------------------------------------------------------------------------------------- for the AI (with his key): the same exact answers */
  function pick(text) {
    const n = N(text), out = [], add = (x) => { if (out.indexOf(x) < 0) out.push(x); };
    if (/ (teach|lesson|learn|explain|what is|how does|why does|mean|understand) /.test(n) && [...NAMES.keys()].some((k) => k.length > 2 && n.includes(' ' + k + ' '))) add('coach_lesson');
    if (/ (trade|trades|loss|lost|lose|stopped|stop out|win|won) /.test(n) && / (why|explain|review|learn|wrong|mistake|happened) /.test(n)) add('coach_trade');
    if (pastDay(n, today()) && / (why|explain|review|happened|day|market|how) /.test(n)) add('coach_day');
    if (/ \d{5}(\.\d+)? /.test(n) || / levels? /.test(n)) add('coach_level');
    if (/ (work|works|tested|test|tried|edge|useful|reliable|proven|rejected) /.test(n)) add('coach_tested');
    return out.slice(0, 3);
  }
  async function run(name, args) {
    const a = obj(args); let r = null;
    if (name === 'coach_lesson') { const l = a.topic ? lessonOf(a.topic) : todays(load()); r = l ? await lesson(l, a.topic ? 'look' : 'lesson') : null; }
    else if (name === 'coach_trade') r = await trade(`${a.bot || ''} ${a.day || ''}`);
    else if (name === 'coach_day') { const d = pastDay(a.day || '', today()); r = d ? await day(d) : null; }
    else if (name === 'coach_level') r = num(+a.price) ? await level(+a.price) : null;
    else if (name === 'coach_tested') { const l = lessonOf(a.idea || ''); r = l ? await works(l) : await idea(a.idea || ''); }
    if (!r) return { result: { found: false } };
    return { result: { answer: clean(r.text.replace(/\n/g, ' '), 1800), source: r.from }, text: r.text, say: r.say, from: r.from, links: r.links, visual: r.visual || undefined, ...(r.private ? { private: true } : {}) };
  }
  /** for the page (coach/index.html): the same state, the same rules */
  const api = { load, save, todays: () => { const s = load(), l = todays(s); save(s); return l; }, live, when, start, answer: (i) => answer(null, i), finish: () => finish(load(), '', true), open: () => open(), due: () => due(load()), streak: () => streak(load()), done: (id) => { const s = load(); s.done[id] = s.done[id] || today(); s.last = { k: 'lesson', id, at: now() }; mark(s); save(s); }, reset: () => { memo = null; paused = false; save(fresh()); }, get, today, dn, course: COURSE };
  return { id: 'coach', defs: DEFS, pick, run, match, ask, api, get holding() { try { const q = open(); return !!q && !isPaused(q); } catch (_) { return false; } } };
}
export default createCoachPack;
