/* JARVIS KNOW (12-25): finds the one fact he means, however he types it, and the guard that stops a wrong number.
 * WIRING (chain.js, the lead's; Reach = the reach pack, which carries both):
 *   1. right after the exact rules, in lookup() and in order(): Reach.know.ask(q), never for private words
 *   2. before norm() of every reply of now, connect, answers, biz and the no-key brain: reach.js's fits(question, reply) (true / false); a misfit
 *      goes on to the next module, and with nobody left it is "That is not in your files, so I will not guess."
 *   createKnow(C) -> { match(text) -> { id, score, margin, slots } | null (instant, no data), ask(text) -> reply | null, why(text) (tests) }
 *     reach.js makes one: reachPack.know. C = reach.js's own helpers, so every number still comes from the site's files, through the same readers.
 *   fits(question, reply) -> true | 'reason': does this answer have the KIND of thing he asked for (a date for "when", his account, his month)?
 *     For the reply of ANY module. A misfit must be dropped: "that is not in your files" is better than a wrong number.
 * How it matches: words -> typo fix (edit distance + sound) -> stem -> one word per meaning (SYN) -> compared with the phrasings of each fact, rare
 * words count most; the account / company / release / maturity he names is a slot, not a word. It answers only over a threshold AND clearly ahead of the
 * second fact, else null. The limits were tuned on phrasings held out of FACTS (tests/test_jarvis_know.mjs prints that score), not on a question bank.
 * No key, no outside host, no write, no DOM, no lookbehind (Safari 16). Word vectors (GloVe, public domain, 392 KB) were tried and left out: +1 point. */

import { botStart } from './now.js?v=12';
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}), num = (x) => (typeof x === 'number' && isFinite(x) ? x : null);

/* ================================================================ words */
const NUMW = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, twenty: 20, thirty: 30, fifty: 50 };
export function plain(s) {
  return (' ' + String(s == null ? '' : s).toLowerCase().replace(/[\u2019\u2018'`]/g, '').replace(/(\d),(?=\d{3})/g, '$1').replace(/[^a-z0-9$%#.:&~]+/g, ' ').replace(/[.:](?=\s|$)/g, ' ').replace(/\s+/g, ' ') + ' ')
    .replace(/ (twenty ?five|25) ?(k|thousand|grand|000)(s?) /g, ' 25k$3 ').replace(/ (fifty|50) ?(k|thousand|grand|000)(s?) /g, ' 50k$3 ').replace(/ 25000 /g, ' 25k ').replace(/ 50000 /g, ' 50k ').replace(/ (10|2|30|3|5|7|20|1) ?(yr|yrs|y|years?)(?= )/g, ' $1 year').replace(/ (one|two|three|five|seven|ten|twenty|thirty) ?(yr|year)s? /g, (m, a) => ` ${NUMW[a]} year `)
    .replace(/ (3|6|1|three|six|one) ?(mo|month) /g, (m, a) => ` ${NUMW[a] || a} month `).replace(/ (t|treasury) ?bills? /g, ' tbill ').replace(/ s ?& ?r /g, ' sr ').replace(/ p ?& ?l /g, ' pnl ').replace(/ non ?farm /g, ' nfp ').replace(/ right now /g, ' now ').replace(/ no longer /g, ' ').replace(/ (the )?(week before|prior week|previous week)( last)? /g, ' last week ').replace(/^ (will|would) /, ' odds ').replace(/ do you think (?!about|of|i )/g, ' odds ').replace(/ so far | yet /g, ' sofar ').replace(/ (lose|risk|drop|down) (today|in a day|a day|per day) /g, ' $1 day ').replace(/ vix (curve|term structure) /g, ' vixcurve ').replace(/ powell /g, ' fed ').replace(/ before (its|it is) (over|gone|done|dead|blown) /g, ' ').replace(/ (?:back )?(?:from |in )?2021 to 2025 /g, ' in 2025 ').replace(/ point of control /g, ' poc ').replace(/ make it (?=[a-z]+ing )/g, ' ');
}
/* one word per meaning. left = the word the facts use */
const SYN = {};
`balance: bal sitting standing stand stands worth equity holding funds
room: cushion slack breathing wiggle leeway drawdown dd drop fall
floor: line limitline dies dead death threshold liquidation breach breached
pass: passing passes passed clear graduate complete target goal goals
need: needs needed required require left remaining away far go short close near closer before
payout: payouts withdrawal withdrawals withdraw withdrawl cashout cash check paycheck payday paid pay pays paying
max: maximum most biggest largest highest cap ceiling top upper greatest furthest farthest limit
min: minimum least smallest lowest tiniest nearest closest tightest fewest
best: safest strongest greatest favorite nicest
worst: weakest riskiest danger worry poorest painful ugliest
split: cut share keep percentage portion mine
odds: chance chances probability likely likelihood shot possibility expect
lose: lost losing loses loss losses bust fail fails blow blows blown blowing blew kill kills die
win: wins won winner winners winning
deadline: expire expires expiration cutoff due clock inactivity inactive idle
trade: trades trading traded position positions fill fills
week: weekly weeks weeklong
month: monthly months
make: made earn earned earning profit profits gain gains income pnl profitable green
cost: price prices pricing costs fee fees charge charges
bot: bots robot robots strategy strategies system
stop: stops stoploss sl
big: large huge major
calm: quiet wild volatile crazy choppy volatility vol nervous
move: moves moved moving swing swings swung react reacts reaction jump violent
usual: usually typical typically average avg normally normal mean median
last: latest previous prior recent newest
next: upcoming coming soonest following
rate: rates yield yields interest
inflation: cpi
jobs: nfp payroll payrolls
fed: fomc powell federal
test: tested tests testing try tried backtest backtested studied study research researched looked
reject: rejected failed dropped dumped killed skipped
version: versions variants variant variations variation runs
lead: leads prospects prospect businesses business
call: calls called calling phone dial ring dialed contacted
site: sites website websites webpage
client: clients customer customers
upfront: deposit front
sofar: sofar
alert: alerts notification notifications notify push notices ping pings
dark: light theme colors
computer: pc laptop desktop machine
on: running online connected awake
buyer: buyers sellers seller bulls bears
absorption: absorbed absorb absorbing
value: poc vah val
gamma: gex
darkpool: dix
vix: fear
stock: stocks shares company companies
report: reports reporting reported
tax: taxes irs
spend: spent spending invested invest sunk
news: headlines headline releases release economic
level: levels
above: resistance over higher
below: support under lower beneath
high: highs
low: lows
overnight: globex
session: sessions
size: sizing contracts contract micros minis lots
risk: risking risked
rule: rules
hour: hours
start: begin starts starting begins started
end: ends ending closes
back: resume resumes restart return again
off: paused pause stopped halted hold
why: reason cause
real: legit actual actually
day: days daily
account: accounts accts acct acc evals eval
decision: decisions decide
wait: waiting waits pending
idea: ideas
setup: setups
brain: forecasts forecast predictions prediction
right: accurate accuracy correct
twin: twins lookalike alike similar
widget: widgets homescreen
voice: voices
total: all together combined sum added overall every whole altogether
often: frequency frequently between
open: opens
fresh: current stale old updated update
range: ranges
unemployment: jobless employment
lookfor: looking
paper: simulation sim simulated
trust: sure
first: 1st`.split('\n').forEach((l) => { const [k, v] = l.split(': '); SYN[k] = k; v.split(' ').forEach((w) => { if (!SYN[w] || SYN[w] === w) SYN[w] = k; }); });
/* a fact about one side never answers a question about the other */
const OPP = [['best', 'worst'], ['above', 'below'], ['high', 'low'], ['max', 'min'], ['pass', 'lose'], ['win', 'lose'], ['next', 'last'], ['up', 'down'], ['on', 'off'], ['support', 'resistance'], ['positive', 'negative'], ['first', 'last'], ['bot', 'account']];
/* words that change WHICH number it is: if he says one, the fact must know it */
const CRIT = new Set('above below best worst max min hot odds split buffer upfront day week month year version usual cost tax curve spend reject lose total size risk often rule count overnight why floor pass room hour paper real call atr vxn win deadline buy sofar vixcurve balance'.split(' '));
const STOP = new Set('a an the is are was were be been am do does did have has had i we my our me us you your it its this that these those of to for in on at by with from and or so if then than as can could would should will shall may might just please pls plz jarvis hey yo ok okay tell show give say know let lets about whats what how hows wheres where whos who which when whens why there here now rn right_ currently atm today get got gets getting like really thing things any some  much many one ones im ive id u ur r n thx thanks think look bro man dude still even also too out not no exactly rough roughly actual sort kind gonna going wanna want'.split(' '));
const TYPE_KEEP = new Set(['why']);
const stem = (w) => (w.length > 4 ? w.replace(/(ing|ed|es|s|ly)$/, '').replace(/(.)\1$/, '$1') : w.length > 3 ? w.replace(/s$/, '') : w);
const SOUND = (w) => w.replace(/^wh/, 'w').replace(/^kn/, 'n').replace(/ph/g, 'f').replace(/ght/g, 't').replace(/ck/g, 'k').replace(/c(?=[eiy])/g, 's').replace(/c/g, 'k').replace(/z/g, 's').replace(/x/g, 'ks').replace(/(.)\1+/g, '$1').replace(/(\w)[aeiouy]+/g, '$1');
/* Damerau distance, stops at 3 */
export function dist(a, b) {
  if (a === b) return 0; if (Math.abs(a.length - b.length) > 2) return 3;
  let p2 = null, p = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) { const c = [i]; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1); } p2 = p; p = c; }
  return p[b.length];
}
/* everyday words that must never be "corrected" into one of ours */
const REAL = new Set('march may april june july august world would could should hour house phone photo place plane plan train rain gate late mate date data mail main man men money honey cook book look took cool pool tool food good wood mood foot boot root room groom broom dentist doctor pizza rice song sing king ring thing bring string cat dog car bar far tar war jar star card cart part party family friend mother father brother sister wife girl boy kid baby gym chest arm leg head hand shift work job boss email text send read write joke story movie music game team win won lose close clothes dinner lunch breakfast coffee water beer wine weather snow rainy sunny warm cold hot color colour green blue red black white mouse horse birth birthday gift present flight hotel trip travel visa passport license rent landlord loan bill bills bank store shop order ship shoe shoes shirt capital country state city town street address name number letter word sentence paragraph essay poem rap recipe ingredient health sleep tired happy sad angry love hate life death school class teacher student exam grade math maths history science planet moon sun earth mars ocean river lake mountain tree flower plant animal bird fish translate spanish french german convert miles kilometers pounds inches feet meters explain teach learn understand meaning mean define president king queen war peace vote law lawyer court police sold sale sell seller fold gold bold cold told hold mold'.split(' '));

/* ================================================================ his own short names and typos -> the names every module knows (chain.js, once, after act.js heard his words) */
const SHORT = [[/ (wut|wat|wht|waht|whta) /g, ' what '], [/ (shuold|shoud|shoudl|shuld|shud) /g, ' should '], [/ (wen|wehn|whn) /g, ' when '], [/ (2day|2dy) /g, ' today '], [/ (2moro|2morrow|tmrw|tmr|tomorow|tommorow|tommorrow) /g, ' tomorrow '], [/ b4 /g, ' before '], [/ (wensday|wendsday|wednsday|weds) /g, ' wednesday '], [/ (acount|accont|acct|accnt)(s?) /g, ' account$2 '],
  [/ (balence|balanse|blance|ballance) /g, ' balance '], [/ (alot) /g, ' a lot '], [/ (pasport|passprt|pass port|passort) /g, ' passport '], [/ (til|till|untill) /g, ' until '], [/ (strats) /g, ' strategies '], [/ (payot|pay out|payoff)(s?) /g, ' payout$2 ']];
/* the same question in his other words -> the wording a rule already answers (whole question; the first that fits) */
const OTHER = [
  [/ (show|give|list|pull up|see) (me )?(every|all|all my|all the|each) (accounts?|evals?|balances?) | every account /, 'how are all my accounts'],
  [/ whats left (for me |to do )?(today|tonight) | what (else )?(do i|have i) (still )?(got|have) (left )?(to do )?today /, 'what do i have to do today'],
  [/ (odds|chances|numbers|percent\w*) .*(real|made up|fake|legit|accurate|bs) | (made up|fake|legit) .*(odds|chances) /, 'how sure are those odds'],
  [/ (lit|zlarior) .*(benched|sidelined|sitting out|shelved|frozen) /, 'is lit paused'], [/ atlas .*(benched|sidelined|sitting out|shelved|frozen) /, 'is atlas paused'],
  [/ (evals?|accounts?|it|they) (die|dies|close|closes|expire|expires|get closed) if .*(dont|do not|no|not|stop) trad\w* .*(week|days) | (go|goes|gone) a week without trad/, 'how many days does mffu give me without a trade'],
  [/ (better|bigger|higher|more) (cut|split|share|percent\w*) | (cut|split) (is )?better /, 'whats the payout split'],
  [/ how (scared|nervous|fearful|jumpy|calm) (is|are) (the )?(market|markets|traders|people|everyone|it) | fear (index|gauge|level) /, 'where is the vix'],
  [/ (options?|option market) (is |are |market |traders )*(pricing|price|expect\w*|implying|imply|say\w*) /, 'how many points a day does vxn expect'],
  [/ (pool|pools|cluster|bunch) of (stops|liquidity|orders) .*(under|below|underneath|down|lower|beneath) | (stops|liquidity) (sitting |resting )?(right )?(under|below|underneath|beneath) /, 'nearest level below'],
  [/ (pool|pools|cluster|bunch) of (stops|liquidity|orders) .*(over|above|up|higher|overhead) | (stops|liquidity) (sitting |resting )?(right )?(over|above|overhead) /, 'nearest level above'],
  [/ (look|looks|looked) like (this|that|today|yesterday|it) .*(before|past|history)?/, 'twin days'], [/ (seen|had) (a |any )?days? like (this|that|today) /, 'twin days'],
  [/ (nq|nasdaq|tech) .*(stronger|weaker|leading|lagging|outperform\w*|beating|behind|ahead of) .*(s and p|s&p|sp500|spx|spy|es|spoos?) | (s and p|s&p|spx|es) .*(stronger|weaker|leading|beating) .*(nq|nasdaq) /, 'nq vs es'],
  [/ (fed|fomc|powell) (last |just )?(move|moved|touch|touched|hike|hiked|cut|raise|raised) (the )?(rates?)?.*$/, null],
  [/ who (reports|report|is reporting|goes) (first|next|soonest) | (first|next) (company |one )?to report /, 'who reports next'],
  [/ (pay|paid|put) (me |us )?(up ?front|down) .*(starter|site|website|start) | (up ?front|down payment) (on|for) (a |the )?(starter|site|website) /, 'whats the deposit'],
  [/ (the |\$)?149 (a month |per month |monthly )?(plan|option|deal|one|month) | whats (the )?\$?149 /, 'no upfront option'],
  [/^(?!.* (?:chances?|odds|ods|likely|atlas|zlarior|rapids?|50k|25k) ).* (if|when) (the )?(market|markets|things|it) (\w+ )?(suck|sucks|tank|tanks|crash|crashes|goes bad|turns bad|go bad|is bad|gets bad|stinks) /, 'whats the bad case'],
  [/ (more|heavier) (buying|buyers) (or|than|vs) (selling|sellers) | (more|heavier) (selling|sellers) (or|than|vs) (buying|buyers) | (what|whats|how) (was |is |did )?(the )?(cumulative )?delta (last|yesterday|look|do|for|on|in|session)/, 'who was in control'],
];
const NOT_OTHER = / (test|tested|page|remind|add|why|explain|mean|means) /;
const ABOUT_ACCT = / (worth|balance|room|floor|pass|passes|passed|blow|blows|blown|blew|bust|lose|lost|left|payout|payouts|funded|doing|sitting|at|account|eval|up|down|odds|chance|toast|dead|dies|die|limit|need|needs|cost|good shape|today|now) /;
export function canon(q) {
  const q0 = String(q == null ? '' : q); if (!q0.trim() || q0.length > 220) return q0;
  let n = ' ' + q0.replace(/\s+/g, ' ').trim().replace(/([?!.,;]+)(?=\s|$)/g, ' $1') + ' ', low = n.toLowerCase(); const was = low;
  for (const [rx, to] of SHORT) { low = low.replace(rx, to); low = low.replace(rx, to); }
  low = low.replace(/ zl[a-z]{2,8} /g, (w) => (dist(w.trim().replace(/s$/, ''), 'zlarior') <= 3 ? ' zlarior ' : w)).replace(/ (atlus|atls|altas|atlast) /g, ' atlas ').replace(/ (rapd|rappid|rapdi)(s?) /g, ' rapid$2 ');
  low = low.replace(/ (?:the |my )?(?:zlarior 25 ?k?|zlarior (?:small|mini|two|2|#2)|(?:small|smaller|little|mini|baby) (?:zlarior 25 ?k?|zlarior|builder(?= (?:account|eval|one|balance|room)))(?: (?:one|account|eval))?) /g, ' the 25k #2 ');
  low = low.replace(/ (?:the |my )?(?:big|bigger|large) zlarior /g, ' the 50k ').replace(/ fifty ?(?:k|grand|thousand) /g, ' 50k ').replace(/ twenty ?five ?(?:k|grand|thousand) /g, ' 25k ');
  if (ABOUT_ACCT.test(low) || / (and|what about|how about) (the |my )?(big|fifty|50 ?k) /.test(low) && low.split(' ').length < 9) low = low.replace(/ (?:the |my )(?:fifty|big (?:one|account|eval)) /g, ' the 50k ').replace(/ fifty (?=blow|blown|pass|room|balance|floor)/g, ' 50k ');
  low = low.replace(/ rapid (?:one|1|#1|number one|number 1|no 1) /g, ' the first rapid ').replace(/ rapid (?:two|number two|number 2|no 2|2|too(?= (?:need|at|have|has|do|is|above|below))) /g, ' rapid #2 ').replace(/ the the /g, ' the ');
  if (!NOT_OTHER.test(low)) { const n1 = low.replace(/['’]/g, '').replace(/ [?!.,;]+(?= )/g, '').replace(/\bwhat is\b/g, 'whats'); for (const [rx, to] of OTHER) if (rx.test(n1)) { if (to) return to; if (/ (when|last time) /.test(n1)) return 'when did the fed last change rates'; } }
  return low === was ? q0 : low.replace(/ ([?!.,;]+)(?=\s|$)/g, '$1').trim();
}

/* ================================================================ slots: the thing he names */
const ACCTS = ['zlarior', 'atlas', 'fresh25', 'rapid1', 'rapid2'], CO = { nvidia: 'NVDA', nvda: 'NVDA', microsoft: 'MSFT', msft: 'MSFT', apple: 'AAPL', aapl: 'AAPL', amazon: 'AMZN', amzn: 'AMZN', broadcom: 'AVGO', avgo: 'AVGO', meta: 'META', facebook: 'META', google: 'GOOGL', googl: 'GOOGL', goog: 'GOOGL', alphabet: 'GOOGL', tesla: 'TSLA', tsla: 'TSLA' };
const PER = '(yesterday|last (?:week|month|year|quarter|night)|this (?:year|quarter)|next (?:week|month|year)|(?:in|for|during|since|back in|of|last|this) (?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)|(?:19|20)\\d\\d|(?:on |last )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?|tomorrow|tonight|this week|this month)';
/** the account(s), company, release, maturity and period named; each is taken out of the words and leaves a mark (~acct ...) */
export function slotsOf(text, fix) {
  let n = plain(text).replace(/~/g, ' '); const s = { a: [], co: null, ev: null, y: null, per: null };
  const take = (rx, f, mark) => { n = n.replace(rx, (m, ...g) => { f(m, g); return ` ${mark || ''} `; }).replace(/\s+/g, ' '); };
  if (fix) n = n.replace(/[a-z]{4,}/g, (w) => { if (w === 'rapids') return w; const l = ['zlarior', 'atlas', 'rapid', 'nvidia', 'microsoft', 'amazon', 'broadcom', 'google', 'tesla'].filter((k) => k !== w && w[0] === k[0] && dist(w, k) <= (k.length > 6 ? 2 : 1) && !REAL.has(w)); return l.length === 1 ? l[0] : w; });
  n = n.replace(/ zlariors? 25k(?:s)?(?: #?2| two| too)? | (?:small|smaller|little|baby|second|other) (?:zlarior|builder|25k)s? | 25k (?:eval )?(?:#2|number 2|number two|no 2|2|two|too|builder|eval) | zlarior (?:#2|2|two|too) /g, ' ~z25 ');
  take(/ rapid(?: eod)? 50k(?: eval)?(?= )| 50k rapid(?: eod)?(?= )| (?:big|bigger|large) rapid(?= )/g, () => { s.r50 = true; }, '~r50');
  take(/ ~z25 /g, () => s.a.push('fresh25'), '~acct');
  take(/ (?:both|the two|two) rapids? | rapids /g, () => s.a.push('rapid1', 'rapid2'), '~acct');
  take(/ (?:the )?(?:second|other|2nd|newer|new) rapid(?: eod)?(?: 25k)? | rapid (?:eod )?(?:25k )?(?:#2|number 2|number two|2|two|too|to(?= (?:at|need|have|sit|do|bal|room|pass|is|$)))(?= )/g, () => s.a.push('rapid2'), '~acct');
  take(/ (?:first |1st )?rapid(?: eod)?(?: 25k)?(?: #?1| one)?(?= )/g, () => s.a.push('rapid1'), '~acct');
  take(/ (?:the )?(?:atlas|atlass|funded (?:25k|account|one|acct)|my funded)(?: funded)?(?: (?:account|acct|25k|one))?(?= )/g, () => s.a.push('atlas'), '~acct');
  take(/ (?:zlarior |builder |big )?50k(?: (?:eval|account|acct|builder|one))?(?= )| (?:the )?big (?:one|account|eval)(?= )/g, () => s.a.push('zlarior'), '~acct');
  take(/ (?:zlarior|zlariors|lit)(?= )/g, () => { s.lit = true; if (!s.a.length) s.a.push('zlarior'); }, '~acct');
  take(/ (?:builder )?25ks?(?= )/g, () => { s.any25 = true; }, '~acct');
  for (const k of Object.keys(CO)) if (n.indexOf(' ' + k + ' ') >= 0 && !(k === 'google' && / (profile|listing|calendar|business) /.test(n)) && !(k === 'meta' && / meta (tag|desc)/.test(n))) { s.co = CO[k]; take(new RegExp(` ${k} `, 'g'), () => 0, '~co'); }
  const ev = [['fomc_min', / (?:fed |fomc )minutes | minutes from the fed /], ['cpi', / (?:core )?(?:cpi|inflation)(?: report| data| print| number)? /], ['nfp', / (?:nfp|payrolls?|jobs (?:report|number|numbers|data|day)|nonfarm)(?: payrolls?| report)? /], ['ppi', / ppi | producer prices? /], ['claims', / (?:jobless|unemployment) claims /], ['ism', / ism /], ['fomc', / (?:fomc|fed)(?: (?:days?|decisions?|meetings?|announcements?))? /]];
  for (const [k, rx] of ev) if (rx.test(n)) { s.ev = k; if (k === 'cpi' && / core /.test(n)) s.core = true; take(rx, () => 0, '~rel'); break; }
  if (!/ \d+ (year|month) /.test(n)) n = n.replace(/ tbill /, ' 3 month tbill ');
  take(/ (\d+) (year|month)(?: treasury| tbill| bill| note| bond| yields?)?(?= )/g, (m, g) => { s.y = g[0] + (g[1] === 'year' ? 'y' : 'm'); }, '~mat');
  take(new RegExp(` ${PER}(?= )`, 'g'), (m) => { if (!s.per) s.per = m.trim(); }, '~per');
  s.a = ACCTS.filter((k) => s.a.includes(k)); s.rest = n; return s;
}

/* ================================================================ what KIND of answer he wants */
export function kindOf(text) {
  const n = plain(text).replace(/ (wen|whn|wehn|whne) /g, ' when ').replace(/ (wat|wut|wht|waht) /g, ' what ').replace(/ (wuts|wats|whts) /g, ' whats ').replace(/ hw /g, ' how ').replace(/ (mutch|mch|muc) /g, ' much ').replace(/ (meny|mny) /g, ' many ');
  if (/ what time (is it|now|it is)( now| right now| rn| in | there|) *$/.test(n)) return 'clock';
  if (/ (what|which|wat) (time|hour)s? | how (early|late) /.test(n)) return 'time';
  if (/^( so| and| ok)* how (much|many) (?!days|weeks|hours)/.test(n)) return / how many /.test(n) ? 'count' : / (odds|chances?) /.test(n) ? 'percent' : 'money';
  if (/ (when|whens|what (day|date)|which (day|date)|by when|how (soon|many days (til|till|until|to))) /.test(n) || / (deadline|date)( for| is)? .*$/.test(n) && / (what|whats) /.test(n)) return 'date';
  if (/ (odds|chances?|probability|likelihood|likely|percent|percentage|%|shot at) /.test(n)) return 'percent';
  if (/ how many /.test(n)) return 'count';
  if (/ (how much|price|cost|costs|balance|worth) /.test(n)) return 'money';
  if (/ (which|who|whos) /.test(n)) return 'which';
  if (/^ (is|are|was|were|do|does|did|can|will|has|have|am) /.test(n)) return 'yesno';
  if (/^ why /.test(n)) return 'why';
  return 'any';
}

/* ================================================================ the guard */
const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
const TOPICS = [
  ['rates', / (yields?|treasur\w*|tbill|curve|interest rates?|fed|fomc|powell) | \d+ (?:year|month) (?!vix)/, /yield|treasur|curve|\bfed\b|fomc|rate|%|basis|VIX/i],
  ['inflation', / (cpi|inflation|ppi) /, /cpi|inflation|ppi|prices|basis|breakeven/i], ['jobs', / (nfp|payrolls?|unemployment|jobless|jobs) /, /payroll|unemploy|jobs?\b|jobless|nfp|farm/i], ['vix', / (vix|vxn) /, /vix|vxn|volatil/i], ['gamma', / (gamma|gex) /, /gamma|dealer/i],
  ['kalshi', / kalshi /, /kalshi|clock bet/i], ['leads', / leads? /, /lead|business|call/i], ['agency', / (websites?|sites?|clients?) /, /site|client|agency|package|lead|page|olympus|deposit|a month/i], ['earnings', / earnings /, /earning|report|nq/i], ['bills', / bills? /, /bill|due|\$|treasur|yield|%/i], ['dentist', / (dentist|doctor|barber|haircut|appointment|flight) /, null], ['tax', / tax(es)? /, /tax/i],
];
/* he names one thing about it: the reply has to be about that thing */
const ASPECT = [
  [/ (the stop|stops? (on|for|loss|size)|stoploss|wide is) /, /stop/i, 'the stop'], [/ risk(s|ing|ed)? (per|on|each|a|in|for)? ?(trade|setup)?/, /risk|room|lost|lose|stop|worst/i, 'the risk'], [/ profit factor /, /profit factor|\bPF\b/i, 'the profit factor'], [/ win ?rate /, /won|win|%/i, 'the win rate'],
  [/ (drawdown|dd) /, /drawdown|room|under its|\bDD\b|lose|loss/i, 'the drawdown'], [/ (slippage) /, /slippage/i, 'slippage'], [/ (commissions?|fees?) (.* )?(trades?|contract|micro|round|mnq) /, /commission|fee|per contract|round/i, 'the trading fee'], [/ how many (live |losing |winning )?trades /, /\btrades?\b/i, 'the number of trades'],
  [/ (blown|blew|busted) /, /blown|blew|lost|lose|room/i, 'a blown account'], [/ (best|worst|most|longest|biggest|largest|highest|lowest) .*(ever|all time) /, /\bever\b|all time|since|so far|none|\bno\b|never|not yet|\$0/i, 'the whole time'], [/ (tick|a point|one point|1 point|\d+ points|per point) (.* )?(worth|on|is|cost|mnq|nq) | (is|worth) (a|one|1) (tick|point) /, /tick|point/i, 'a point'],
  [/ how many (points|pts) /, /points|pts/i, 'points'], [/ how (bad|big|wild|violent) .* nq /, /points|pts|%/i, 'the size of the move'], [/ (the|a|sales|cold) call (?!engine)/, /call|lead|script|say/i, 'the call'],
  [/ how many days /, /\bdays?\b|\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun|today|tomorrow)\b/, 'days'],
  [/ core /, /core/i, 'the core number'], [/ revisions? /, /revision|edit|change/i, 'revisions'], [/ text (the )?(leads?|them|people|clients?|businesses) /, /text|sms|consent/i, 'texting'],
  [/ resets? /, /reset/i, 'a reset'], [/ refunds? /, /refund|not now|cannot/i, 'a refund'], [/ (dollar|dxy) (doing|at|index|up|down|strong|weak) /, /dollar|dxy/i, 'the dollar'], [/ (is|are|did|does|wheres?|whats|hows?) es /, /\bES\b/, 'ES'], [/ (work|shift)s? (last|this|next|did|hours) | hours did i work /, /work|shift|hour|off/i, 'work'],
  [/ streak /, /streak|in a row|straight/i, 'a streak'], [/ (gold|oil|bitcoin|btc|crypto|euro|silver) /, /gold|oil|crude|bitcoin|btc|crypto|euro|silver|kalshi/i, 'that market'], [/ (pay|paid|spend|spent) for /, /paid|price|cost|eval|spent|\$[\d,.]+ (a|per|once)/i, 'the price'], [/ (expect|expected|forecast|consensus)(ed)? .*~|consensus /, /expect|forecast|consensus/i, 'the forecast'],
];
/* status lines (balance, to go, room; bots on or off): right for "how is it", never for anything more exact */
const STATUS = { acct: 'acct.balance acct.profit acct.pass acct.target acct.room acct.floor acct.mll accts.all accts.count accts.tight accts.roomy accts.lead accts.far accts.upmost accts.downmost pay.need pay.when odds.good', bots: 'bot.on bot.why bot.back bot.paper pc.on pc.last', agency: 'ag.leads ag.hot ag.called ag.first ag.price ag.starter ag.engine ag.3d ag.monthly ag.sold ag.noup' };
const statusWords = {};
function onlyStatus(q, kind) {
  if (!statusWords[kind]) { const o = statusWords[kind] = new Set(('doing going good ok okay alive safe today now week balance numbers status update report worried worry check overview standing health fine progress ready trouble live trading trade running down up money' + (kind === 'bots' ? ' armed arm order orders alarm wrong broken problem happening light pc account' : ' left big')).split(' ').map((w) => SYN[w] || stem(w))); MORE.split('\n').forEach((l) => { const i = l.indexOf(': '); if (STATUS[kind].split(' ').includes(l.slice(0, i))) plain(l.slice(i + 2).replace(/\|/g, ' ')).split(' ').forEach((w) => w && o.add(SYN[w] || stem(w))); }); }
  return plain(q).trim().split(' ').filter((w) => /^[a-z]{3,}$/.test(w) && !STOP.has(w) && !statusWords[kind].has(SYN[w] || stem(w)));
}
const EV_SAID = { cpi: /cpi|inflation|consumer price/i, nfp: /payroll|jobs|nfp|unemploy/i, ppi: /ppi|producer/i, claims: /claims/i, ism: /\bism\b/i, fomc: /\bfed\b|fomc|release|news/i };
const NAMES_CO = { NVDA: /nvidia/i, MSFT: /microsoft/i, AAPL: /apple/i, AMZN: /amazon/i, AVGO: /broadcom/i, META: /meta/i, GOOGL: /google|alphabet/i, TSLA: /tesla/i };
const NAMED = { zlarior: /50K/i, atlas: /ATLAS/i, fresh25: /25K #2|fresh 25K|second 25K/i, rapid1: /Rapid(?: EOD)?(?: 25K)?(?! ?(?:EOD )?(?:25K )?#2)/i, rapid2: /Rapid(?: EOD)?(?: 25K)? #2/i };
const DATEISH = /\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d|\b\d{4}-\d\d-\d\d|\b\d{1,2}\/\d{1,2}\b|\b(today|tomorrow|tonight|yesterday|now|ago|already|daily|every \w+|weekdays?|no date|not yet|no (payout )?date|never|paused|on hold|as soon as|after|until|once|in \d+ (days?|hours?|minutes?|weeks?)|\d+ (calendar )?(days?|hours?))\b/i;
const TIMEISH = /\b\d{1,2}(:\d\d)? ?(am|pm)\b|\b\d{1,2}:\d\d\b|\bno (time|set)|\bnoon|midnight|not (on|in)|cannot|never|do not|no /i;
const REFUSE = /\b(i (do not|dont|cannot|can not|can't|don't)|not in your files|no (real |live )?trades?|nothing|not on file|no file|i have no|i find no|paper only|i never|only you)\b/i;
/* the reply has his word in it, or it is the made / lost line he asked for ("ATLAS today: +$514.18"): then the label "accounts" on it means nothing */
const RESULT = /^(mak(e|ing)|made|earn\w*|win|won|lose|lost|profit|gain\w*|pnl|money)$/;
const SAME = { take: /\btrades?\b/i, taking: /\btrades?\b|until|entr(y|ies)/i, stop: /stop|until/i, pipeline: /pipeline|leads|first year/i, agency: /agency|leads|client/i, business: /agency|leads|client/i };
const saysIt = (w, t) => (SAME[w] ? SAME[w].test(t) : RESULT.test(w) ? /[+\-\u2212]\$\d|\$0 collected|\b\d+ (won|lost)\b/i.test(t) : new RegExp(`\\b${stem(w)}`, 'i').test(t));
/** true, or in words why this reply does not answer that question. Strict only where a wrong number could slip in. */
export function fits(question, reply, now) {
  const r = obj(reply), t = String(r.text || ''), n = plain(question), k = kindOf(question), S = slotsOf(question, true); if (!t) return 'empty';
  if (/^(r_open|r_which|r_list|nav|act|confirm|draft|refuse|secret|hands|n_hands|buy|n_buy|not_here|kept_private|maths|smalltalk|chat|promise|two|r_two|r_compare|r_search)$/.test(r.intent || '') || r.src === 'act' || r.src === 'agent' || r.src === 'eyes' || r.src === 'rules' || r.src === 'search') return true;
  const clockReply = /^(it is|its|it's|right now it is|the time is)[^.]{0,20}\d{1,2}:\d\d/i.test(t) || /^(time|clock|c_time)$/.test(r.intent || '');
  if (clockReply && k !== 'clock' && !/ (what|whats) (is )?the time | time (in|now|is it) /.test(n)) return 'the clock, not the time asked for';
  if (clockReply) return true;
  if (/say yes or no\W*$/i.test(t) && /^ (how|what|whats|when|why|which|who|where|is|are|do|does|did) /.test(n)) return 'an action, he asked a question';
  if (/\b\d+ trades? in the last \d+ days\b/i.test(t) && !/ (trades?|traded|trading|bots?|we|did (i|we|the bots?|atlas|zlarior|lit)|journal|setups?|win|won|lost) /.test(n)) return 'a trade count nobody asked for';
  if (/^(NQ market (is )?(open|closed)|CME hours)/i.test(t) && !/ (open|opens|opened|close|closes|closed|hours?|holiday|session|halt|trading|christmas|early) /.test(n)) return 'the market hours, he asked something else';
  const hasNum = /\d/.test(t), whole = t + ' ' + String(r.from || '') + ' ' + arr(r.links).map((l) => obj(l).label).join(' '), refuse = REFUSE.test(t.split(/[;\n]|\. /)[0].slice(0, 160));
  for (const [id, q, a] of TOPICS) if (q.test(n) && !(/^(rates|inflation|jobs)$/.test(id) && / (bots?|trade|trading|sit out|stop for|block|atlas|zlarior|lit) /.test(n)) && hasNum && !refuse && !(a && a.test(id === 'rates' || id === 'inflation' || id === 'jobs' ? t : whole))) return `about ${id}, the answer is not`;
  if (!refuse) for (const [q, a, w] of ASPECT) if (q.test(n) && !a.test(t)) return `not about ${w}`;
  const st = /^(acct|n_acct|n_accts|accounts)$/.test(r.intent || '') ? 'acct' : r.intent === 'bots' || r.intent === 'agency' ? r.intent : '';
  if (st && !refuse) { if (st !== 'agency' && / (if|why|when did) /.test(n) && !/paused|because|since|your choice/i.test(t) && !onlyStatus(S.rest, st).some((w) => saysIt(w, t))) return 'a status line, not the answer'; const x = /^(money|count|percent|date|time)$/.test(k) || / (what|whats) (is |are |was )?(the|my|its|our) |^ (max|maximum|average|avg|total) /.test(n) ? onlyStatus(S.rest, st) : []; if (x.length && !x.some((w) => saysIt(w, t))) return `a status line, it says nothing about ${x[0]}`; }
  if (hasNum && !refuse) {
    if (S.a.length && !S.any25) { const said = ACCTS.filter((x) => NAMED[x].test(t)); if (said.length && !S.a.some((x) => said.includes(x)) && !(S.lit && /zlarior|LIT/i.test(t))) return `about ${said[0]}, he asked ${S.a[0]}`; }
    if (S.a.length && r.src === 'brain' && !/zlarior|atlas|rapid|\bLIT\b|25K|50K|account/i.test(t)) return `nothing about ${S.a[0]}`;
    if (S.ev && S.ev !== 'fomc_min' && !EV_SAID[S.ev].test(t)) return `nothing about ${S.ev}`;
    if (/first payout(:|[^.\n]* around ) ?/i.test(t) && / (when|whens|wen|dates?|day|soon) /.test(n) && !r.tradingOn && !/paused|on hold/i.test(t)) return 'a payout date that ignores whether trading is on';
    if (S.co && !NAMES_CO[S.co].test(t)) return `nothing about ${S.co}`;
    if (S.per) {
      const p = S.per, mo = MONTHS.find((m) => new RegExp(` ${m.slice(0, 3)}[a-z]*$`).test(' ' + p) && !/day$/.test(p)), yr = (/(19|20)\d\d/.exec(p) || [])[0], past = /last|yesterday|back|during/.test(p) || (k !== 'date' && / (did|was|were|made|lost|went|had) /.test(n));
      if (yr && !t.includes(yr) && !/2021-25/.test(t)) return `no word about ${yr}`;
      if (mo && !new RegExp(`\\b${mo.slice(0, 3)}`, 'i').test(t)) return `no word about ${mo}`;
      if (mo && past && r.src !== 'connect' && !new RegExp(`\\b${mo.slice(0, 3)}`, 'i').test(t.split('\n')[0] + t)) return `no word about ${mo}`;
      if (/^(last|next) month$/.test(p)) { const d = new Date(num(now) || Date.now()), m = MONTHS[(d.getMonth() + (p[0] === 'l' ? 11 : 1)) % 12].slice(0, 3); if (!new RegExp(`\\b${m}|${p}|\\ba month\\b|this month`, 'i').test(t)) return `no word about ${p}`; }
      if (p === 'this year' && !/this year|so far|20\d\d/i.test(t)) return 'no word about this year';
      if (/^(on |last )?(mon|tues|wednes|thurs|fri|satur|sun)days?$/.test(p) && !DATEISH.test(t.replace(/\(PC report[^)]*\)/, ''))) return `no word about ${p}`;
      if (/^(last|next) (year|quarter)$/.test(p) && !/year|quarter|20\d\d/i.test(t)) return `no word about ${p}`;
      if (/^this (week|month)$/.test(p) && k !== 'date' && !/this (week|month)|so far|today|\bnow\b|next|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d/i.test(t)) return `no word about ${p}`;
      if (/^(yesterday|last week|last night)$/.test(p) && !/yesterday|last|\b(mon|tue|wed|thu|fri|sat|sun)|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d|overnight|newest/i.test(t)) return `no word about ${p}`;
    }
    if (/ all (of them|the accounts|accounts|my accounts|of my) | every account | all together /.test(n) && !S.a.length && ACCTS.filter((x) => NAMED[x].test(t)).length === 1 && !/account/.test(t.replace(/an account/g, ''))) return 'one account, he asked for all';
    if (/ (roof\w*|plumb\w*|electric\w*|landscap\w*|restaurants?|detail\w*|dentists|hvac) /.test(n) && / (leads?|business\w*|how many) /.test(n) && !new RegExp(/ (roof|plumb|electric|landscap|restaurant|detail|dentist|hvac)/.exec(n)[1], 'i').test(t)) return 'all leads, not that trade';
    const dn = / (\d{1,2})(st|nd|rd|th) /.exec(n); if (dn && !new RegExp(`\\b${dn[1]}\\b`).test(t)) return `no word about the ${dn[1]}${dn[2]}`;
    if (k === 'date' && !DATEISH.test(t.replace(/\(PC report[^)]*\)/, ''))) return 'he asked when, there is no date';
    if (k === 'time' && !TIMEISH.test(t)) return 'he asked what time, there is no time';
    if (k === 'percent' && !/^\W*(will|would)\b/i.test(question) && !/%|in 100|percent|coin|odds|no edge|1 in|likely|every \d|of \d+/i.test(t)) return 'he asked for a chance, there is none';
    if (/ (on )?(average|avg|usually|typically|typical|normally|on a normal) /.test(n) && !/averag|usual|typical|normal|median|about|expected|middle half/i.test(t)) return 'one day, not the average';
    if (/ (average|avg) /.test(n) && / (range|move|day) /.test(n) && !/averag|avg|usual/i.test(t)) return 'one day, not the average';
    if (/ (maximum|max|most i can|biggest|largest|cap) /.test(n) && / (payout|withdraw\w*|pull|take out|take|request|cash out) /.test(n) && !/\b(up to|max|most|maximum|at a time|a time)\b/i.test(t)) return 'he asked for the most';
    if (/ fomc | fed /.test(n) && / (next|when) /.test(n) && / (decision|decide|decides|meet|meets|meeting|rate) /.test(n) && !/decision|decid|meet/i.test(t.replace(/minutes[^.\n]*/gi, ''))) return 'the minutes, not the decision';
    if (/ (upfront|up front|down payment|deposit) /.test(n) && !/deposit|upfront|to start|down/i.test(t)) return 'the price, not the part upfront';
    if (/ (versions?|variants?|variations?) /.test(n) && !/version|variant|variation/i.test(t)) return 'not the number of versions';
  }
  if (!hasNum && !refuse && (k === 'money' || k === 'count') && !/\b(no|not|none|zero|nothing|never|one|two|three|free|paused|off|yes|all|every)\b/i.test(t)) return 'he asked how much, there is no number';
  return true;
}

/* ================================================================ the facts: [id, kind of answer, slots it needs, read(S), phrasings]
   kinds: money date time count percent which yesno text. slots: a = one account, a? = may name one, co, ev, y; per = a period it can answer. */
function table(C) {
  const { get, world, weeks, Q, usd, usd2, n0, dn, plural, first, needs, oddsOf, day, addDays, acctSrc, from, RAPID25 } = C;
  const sinceNow = (ms) => (typeof C.since === 'function' ? `, ${C.since(ms)}` : '');
  const out = (text, src, page) => ({ text, ...src, page });
  const rows = async (S, dflt) => { const W = await world(), k = S.a.length ? S.a : S.any25 ? ['atlas', 'fresh25', 'rapid1', 'rapid2'] : dflt || []; return { W, l: (k.length ? W.rows.filter((r) => k.includes(r.key)) : W.rows) }; };
  const each = (f, page) => async (S) => { const { W, l } = await rows(S); return l.length ? out(l.map(f).join('\n'), acctSrc(W), page || 'mffu') : null; };
  const isR = (r) => /^rapid/.test(r.key), start = (r) => (r.funded ? 0 : r.key === 'zlarior' ? 50000 : 25000);
  const rules = async (key) => { const j = await get('ledger/rules.json'), p = obj(obj(j).plans), l = obj(obj(j).limits); return j ? { pay: obj(obj(p[key === 'zlarior' ? 'builder_50k' : 'builder_25k']).payout), lim: obj(l[key === 'zlarior' ? 'builder_50k' : 'builder_25k']), src: from('MFFU Builder rules (your ledger file)', obj(j.source).built) } : null; };
  const RSRC = { from: `MFFU Rapid EOD 25K rules · checked ${RAPID25.checked}`, ms: null };
  const per = (f) => async (S) => { const { W, l } = await rows(S, ['atlas']); if (!l.length) return null; const o = []; let src = RSRC; for (const r of l) { const R = await rules(r.key); if (!R) return null; if (!isR(r)) src = R.src; o.push(f(r, R, W)); } const u = [...new Set(o.filter(Boolean))]; return u.length ? out(u.join('\n'), src, 'payouts') : null; };
  const best = (val, hi, say) => async () => { const W = await world(), l = W.rows.filter((r) => num(val(r, W)) != null).sort((a, b) => (hi ? val(b, W) - val(a, W) : val(a, W) - val(b, W))); return l.length ? out(say(l[0], l.slice(1), W), acctSrc(W), 'mffu') : null; };
  const goalSrc = (W) => from('The goals file', obj(W.goals).updated);
  const odds = (lost) => async (S) => { const { W, l } = await rows(S, ['atlas']); const o = l.map((r) => { const x = oddsOf(W.goals, r.key); if (!x) return r.key === 'rapid2' ? `${r.name} has no odds of its own on file.` : ''; if (lost) return x.lostGood == null ? `${r.name}: the chance to lose it is not on file.` : `${r.name}: about ${x.lostGood} in 100 to be lost ${r.funded ? 'before its first payout' : 'or too low to trade first'} in a market like 2026, ${x.lostBad} in 100 in one like 2021-25.`; return `${r.name}: about ${x.good} in 100 for its ${x.word} by ${x.by} in a market like 2026, ${x.bad} in 100 in one like 2021-25.`; }).filter(Boolean); return o.length ? out(`${o.join('\n')}\n${W.pause ? 'That is for a January with ATLAS on all month; it is off now.' : 'With ATLAS on all month.'} An estimate, not a promise.`, goalSrc(W), 'payouts') : null; };
  const oddsRank = (hi) => async () => { const W = await world(), l = W.rows.filter((r) => !r.funded).map((r) => ({ r, o: oddsOf(W.goals, r.key) })).filter((x) => x.o).sort((a, b) => (hi ? b.o.good - a.o.good : a.o.good - b.o.good)); return l.length ? out(`${hi ? 'Best' : 'Worst'} odds to pass by ${l[0].o.by}: ${l[0].r.name}, about ${l[0].o.good} in 100 in a market like 2026 (${l[0].o.bad} in one like 2021-25). Then ${l.slice(1).map((x) => `${x.r.name} ${x.o.good}`).join(', ')}. The Rapid #2 has no odds of its own on file.`, goalSrc(W), 'payouts') : null; };
  const hub = (file, page, label, f) => async (S) => { const j = await get(`nq/hubs/${file}.json`), t = j && f(j, S); return t ? out(t, from(label, j.asof), page) : null; };
  const row = (j, k) => arr(j.today).find((x) => String(x.k).indexOf(k) === 0) || {};
  const EV = { cpi: ['cpi', 'CPI'], nfp: ['nfp', 'the jobs report'], ppi: ['ppi', 'PPI'], fomc: ['fomc', 'a Fed decision'], claims: ['claims', 'jobless claims'], ism: ['ism_m', 'ISM manufacturing'] };
  /* the release calendar: big ones by name, small ones counted */
  const t12 = (x) => { const [h, m] = String(x).split(':').map(Number); return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'} ET`; }, ev1 = (e) => `${e.title}, ${dn(e.date)} at ${t12(e.time)}`;
  const cal = (f) => hub('events', 'calendar', 'Event clock', (j, S) => f(arr(j.events).filter((e) => e.date >= day()), S));
  const span = (l, a, b, w) => { const x = l.filter((e) => e.date >= a && e.date <= b), big = x.filter((e) => e.impact === 'high'), sm = x.filter((e) => e.impact !== 'high'), nx = l.find((e) => e.impact === 'high' && e.date > b); return `${big.length ? `Big releases ${w}: ${big.map(ev1).join('; ')}.` : `No big release ${w}.`}${sm.length ? ` Smaller: ${sm.map(ev1).join('; ')}.` : ''}${!big.length && nx ? ` The next big one: ${ev1(nx)}.` : ''}`; };
  const coMove = (j, S) => { const c = arr(j.cos).find((x) => x.tick === S.co), h = c && arr(c.hist).slice(-1)[0]; return c ? `NQ usually moves about ${n0(c.abs_pts)} points (${n0(c.abs_pct, 2)}%) the day after ${c.name} reports; up ${n0(c.up)} of ${n0(c.prints)} times.${h ? ` After the last one (${dn(h.d)}): ${h.mv > 0 ? '+' : ''}${n0(h.mv, 1)} points (${h.pct > 0 ? '+' : ''}${n0(h.pct, 2)}%) by the next close.` : ''}` : null; };
  const offer = (f, page) => async () => { const j = await get('agency/offers/offers.json'), t = j && f(j, (id) => arr(j.packages).concat(arr(j.extras)).find((x) => x.id === id) || {}); return t ? out(t, from('Your offer list', j.as_of), page || 'agencyhq') : null; };
  const hot = async () => { const j = await get('agency/leads/summary.json'), m = /(\d+) hot/.exec(String(obj(j).next)); return j ? { j, hot: m ? +m[1] : null, src: from('The lead list', j.t) } : null; };
  const litDoc = async (title, i) => { const j = await get('jarvis/strategy-facts.json'), s = obj(arr(obj(j).sections).find((x) => new RegExp('^' + title, 'i').test(x.title))), l = arr(s.lines); return l.length ? out((i ? i.map((k) => l[k]).filter(Boolean) : l.slice(0, 2)).join(' '), { from: 'The LIT strategy file', ms: null }, 'brains') : null; };
  const fnd = async (f) => { const j = await get('research/foundry/leaderboard.json'); return j ? out(f(j), from('The strategy tests', j.generated), 'foundry') : null; };
  const wk = (f) => async (S) => { const j = await weeks(); if (!j) return null; const last = /last week/.test(S.per || ''), w = j.weeks[last ? 1 : 0], t = w && f(w, last ? `Last week (${w.label})` : `This week (${w.label})`, S); return t ? out(t, from('The week file', j.built), 'week') : null; };
  const all = (w) => arr(w.accounts).flatMap((a) => arr(a.trades).filter((t) => t.mode === 'live' && num(t.usd) != null).map((t) => ({ ...t, acct: a.name })));
  const nm = (r) => r.name, two = (f) => (l) => l.slice(0, 2).map(f).join(', ');
  return [
    /* accounts */
    ['acct.balance', 'money', 'a', each((r) => `${nm(r)} is at ${usd(r.bal, r.funded)}${r.funded ? ' (MFFU counts it from $0)' : ''}, ${usd(r.go)} ${r.funded ? 'to the first payout' : 'to pass'}, ${usd(r.room)} of room.`), '~acct balance|whats ~acct at|how much is in ~acct|how is ~acct doing|where is ~acct|~acct account balance|what does ~acct have in it|~acct status|whats ~acct sitting at|how much money is in ~acct|~acct number|update on ~acct'],
    ['acct.profit', 'money', 'a', each((r) => { const d = r.bal - start(r); return `${nm(r)} is ${d >= 0 ? 'up' : 'down'} ${usd(Math.abs(d))} since it started, at ${usd(r.bal, r.funded)}.${r.funded ? ' Not money until MFFU pays it out.' : ''}`; }), '~acct profit so far|how much is ~acct up|is ~acct up or down|how much has ~acct made|total profit on ~acct|how much is ~acct down|~acct gains so far|is ~acct green|is ~acct in profit|what has ~acct earned overall'],
    ['acct.pass', 'money', 'a', each((r) => (r.funded ? `${nm(r)} already passed. It needs ${usd(r.go)} more for its first payout.` : `${nm(r)} needs ${usd(r.go)} more to pass. It is at ${usd(r.bal)}, target ${usd(r.bal + r.go)}.`)), 'how much does ~acct need to pass|how far is ~acct from passing|~acct to target|how much more for ~acct|what does ~acct still need|~acct left to pass|how close is ~acct to passing|profit left on ~acct to pass|how much more does ~acct need|distance to target on ~acct|~acct needs how much more to pass'],
    ['acct.target', 'money', 'a', each((r) => (r.funded ? `${nm(r)} has no pass target: it is funded. The first payout comes at $${n0(1350)} (it shows ${usd(r.bal, true)}).` : `${nm(r)} passes at ${usd(r.bal + r.go)}. It is at ${usd(r.bal)}.`)), 'what balance does ~acct pass at|whats the target on ~acct|~acct profit target|at what number does ~acct pass|goal balance for ~acct|what does ~acct have to reach'],
    ['acct.room', 'money', 'a', each((r) => `${nm(r)} has ${usd(r.room)} of room left of ${usd(r.max)}.`), 'how much room does ~acct have|room on ~acct|how much can ~acct lose|~acct cushion|~acct drawdown left|how much can ~acct drop before its gone|how much slack does ~acct have|how far can ~acct fall|what can ~acct still lose|~acct breathing room|losses left on ~acct before it blows'],
    ['acct.floor', 'money', 'a', each((r) => `${nm(r)} ends if it touches ${usd2(r.bal - r.room)}. It is at ${usd(r.bal, r.funded)}, so ${usd(r.room)} of room.`), '~acct floor|what number kills ~acct|where does ~acct die|liquidation level on ~acct|at what balance does ~acct blow|~acct drawdown line|what is the lowest ~acct can go|balance where ~acct is dead|~acct fail level|max loss line on ~acct'],
    ['acct.dll', 'money', 'a', per((r, R) => (isR(r) ? `${nm(r)}: $500 a day, a pause until 6 PM ET and not a fail (the option you bought).` : `${nm(r)}: ${usd(R.lim.dll)} a day (Builder ${r.key === 'zlarior' ? '50K' : '25K'}).`)), 'daily loss limit on ~acct|how much can ~acct lose in one day|~acct daily limit|max loss per day on ~acct|how much can i lose today on ~acct|daily drawdown for ~acct|one day loss cap ~acct|whats the most ~acct can lose in a day'],
    ['acct.maxsize', 'count', 'a', per((r, R) => (isR(r) ? `${nm(r)}: at most 20 micros or 2 minis.` : `${nm(r)}: at most ${n0(R.lim.max_micros)} micros or ${n0(R.lim.max_minis)} minis.`)), 'max contracts on ~acct|how many contracts can ~acct trade|~acct max size|biggest size allowed on ~acct|contract limit on ~acct|how many micros can ~acct hold|how many minis on ~acct|position limit for ~acct'],
    ['acct.mll', 'money', 'a', each((r) => `${nm(r)}: ${usd(r.max)} is the most it can be under its best close. ${usd(r.room)} of that is left now.`), 'max loss on ~acct|total drawdown allowed on ~acct|max drawdown for ~acct|how big is the drawdown on ~acct|trailing drawdown size ~acct|overall loss limit ~acct'],
    ['accts.all', 'text', '', () => Q('how are my accounts'), 'how are my accounts|all account balances|account overview|show all balances|how are we doing on the accounts|rundown of the accounts|balances please|state of my accounts|every account'],
    ['accts.count', 'count', '', () => Q('how many evals am i running'), 'how many accounts do i have|how many evals am i running|number of accounts|how many are funded|how many live accounts|count of my evals|which accounts are funded|which ones are still evals'],
    ['accts.tight', 'which', '', best((r) => r.room, false, (a, l) => `${nm(a)} has the least room: ${usd(a.room)} of ${usd(a.max)}. Then ${two((r) => `${nm(r)} ${usd(r.room)}`)(l)}.`), 'which account has the least room|which account is closest to blowing|weakest account|which one is in danger|account closest to the floor|tightest account|which account is about to die|which account should i worry about|riskiest account|which one could blow first'],
    ['accts.roomy', 'which', '', best((r) => r.room, true, (a, l) => `${nm(a)} has the most room: ${usd(a.room)} of ${usd(a.max)}. Then ${two((r) => `${nm(r)} ${usd(r.room)}`)(l)}.`), 'which account has the most room|safest account|account with the biggest cushion|which one is safest|which account can lose the most|most breathing room'],
    ['accts.lead', 'which', '', best((r) => (r.funded ? null : -r.go / (r.key === 'zlarior' ? 3000 : 1500)), true, (a, l) => `${nm(a)} is furthest along: ${usd(a.go)} of ${usd(a.key === 'zlarior' ? 3000 : 1500)} to go. In dollars the least is ${nm([a].concat(l).sort((x, y) => x.go - y.go)[0])}, ${usd([a].concat(l).sort((x, y) => x.go - y.go)[0].go)} to go.`), 'which account is closest to passing|which eval is furthest along|which one passes first|best eval right now|which account needs the least to pass|who is nearest the target'],
    ['accts.far', 'which', '', best((r) => (r.funded ? null : r.go), true, (a, l) => `${nm(a)} needs the most: ${usd(a.go)} to pass. Then ${two((r) => `${nm(r)} ${usd(r.go)}`)(l)}.`), 'which account is furthest from passing|which account needs the most to pass|which eval is behind|which one has the longest way to go|least progress account'],
    ['accts.upmost', 'which', '', best((r) => r.bal - start(r), true, (a, l) => `${nm(a)} is up the most: ${usd(a.bal - start(a), true)} since it started. Then ${two((r) => `${nm(r)} ${usd(r.bal - start(r), true)}`)(l)}.`), 'which account made the most|best performing account|most profitable account|which account is up the most|top account by profit|which account is doing best'],
    ['accts.downmost', 'which', '', best((r) => r.bal - start(r), false, (a, l) => `${nm(a)} is the worst by profit: ${usd(a.bal - start(a), true)} since it started. Then ${two((r) => `${nm(r)} ${usd(r.bal - start(r), true)}`)(l)}.`), 'which account lost the most|worst performing account|which account is down the most|least profitable account|which account is doing worst|which accounts are red'],
    ['accts.roomsum', 'money', '', () => Q('whats my total room across all accounts'), 'total room across all accounts|combined cushion|all my room added up|how much can all accounts lose together|sum of the room'],
    ['accts.profitsum', 'money', '', async () => { const W = await world(), s = W.rows.reduce((x, r) => x + r.bal - start(r), 0); return W.rows.length ? out(`${usd(s, true)} over ${plural(W.rows.length, 'account')} since each started: ${W.rows.map((r) => `${nm(r)} ${usd(r.bal - start(r), true)}`).join(', ')}. Account profit is not money until MFFU pays it.`, acctSrc(W), 'mffu') : null; }, 'total profit across all accounts|how much are all accounts up together|combined profit|overall profit on my accounts|net profit of every account|all accounts added up profit'],
    ['accts.age', 'date', '', async () => { const W = await world(); return W.rows.length ? out(`The balances are from ${acctSrc(W).from.replace(/^The /, 'the ')}${num(acctSrc(W).ms) ? ` (${dn(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(acctSrc(W).ms)))})` : ''}.`, acctSrc(W), 'mffu') : null; }, 'how old are these account numbers|when were the balances updated|how fresh are the account balances|last account update|are the balances current|when did the balances last change'],
    /* payouts */
    ['pay.when', 'date', 'a?', (S) => (S.a.length && !S.a.includes('atlas') ? rows(S).then(({ W, l }) => (l.length ? out(l.map((r) => `${nm(r)}: no payout date. It has to pass first (${usd(r.go)} to go), then earn its buffer.`).join('\n'), acctSrc(W), 'payouts') : null)) : Q('when is my next payout')), 'when do i get paid|when is my first payout|payday|when does ~acct pay out|next payout date|when do i get my first check|when will i see money from mffu|when can i withdraw from ~acct|how soon do i get paid|date of the first payout|when is the money coming'],
    ['pay.need', 'money', 'a?', async (S) => { const { W, l } = await rows(S.a.length ? S : { a: ['atlas'] }); return l.length ? out(l.map((r) => (r.funded ? `${nm(r)} needs ${usd(r.go)} more for its first payout: MFFU pays $250 at $${n0(1350)}, it shows ${usd(r.bal, true)}.` : `${nm(r)} is still an eval: ${usd(r.go)} to pass first.`)).join('\n'), acctSrc(W), 'payouts') : null; }, 'how close is ~acct to a payout|how much more until the payout|how much does ~acct need for a payout|profit left to first payout|how far from getting paid|what do i need to cash out ~acct|how much till ~acct pays|distance to first payout'],
    ['pay.first', 'money', 'a?', per((r, R) => (isR(r) ? `Rapid 25K: from ${usd(RAPID25.payout_min)} above a ${usd(RAPID25.buffer)} buffer, once funded.` : `Builder ${r.key === 'zlarior' ? '50K' : '25K'}: the first payout is ${usd(R.pay.min)}, at ${usd(R.pay.buffer + R.pay.min)} of profit. You keep ${R.pay.split * 100}%: ${usd(R.pay.min * R.pay.split)}.`)), 'whats the first payout amount|how big is the first payout|how much is my first payout|first payout size|what will the first check be|how much will the first withdrawal be'],
    ['pay.max', 'money', 'a?', per((r, R) => (isR(r) ? '' : `Builder ${r.key === 'zlarior' ? '50K' : `25K${r.key === 'atlas' ? ' (ATLAS)' : ''}`}: up to ${usd(R.pay.max)} at a time, from ${usd(R.pay.buffer + R.pay.max)} of profit.`)), 'max payout on ~acct|whats the most i can take out at once|biggest payout i can request|payout cap|largest withdrawal allowed|how much can i pull at one time|upper limit on a payout|most i can withdraw from ~acct|maximum withdrawal'],
    ['pay.min', 'money', 'a?', per((r, R) => (isR(r) ? `Rapid 25K: ${usd(RAPID25.payout_min)} is the smallest payout.` : `Builder ${r.key === 'zlarior' ? '50K' : '25K'}: ${usd(R.pay.min)} is the smallest payout, at ${usd(R.pay.buffer + R.pay.min)} of profit.`)), 'minimum payout on ~acct|smallest payout i can take|least i can withdraw|lowest withdrawal allowed|min payout|smallest amount mffu pays'],
    ['pay.buffer', 'money', 'a?', per((r, R) => (isR(r) ? `Rapid 25K: the buffer is ${usd(RAPID25.buffer)} of profit that stays in the account.` : `Builder ${r.key === 'zlarior' ? '50K' : '25K'}: the buffer is ${usd(R.pay.buffer)} of profit that stays in the account.`)), 'whats the buffer on ~acct|payout buffer|how much has to stay in ~acct|safety net amount|how much profit do i have to leave in|buffer before a payout'],
    ['pay.split', 'percent', 'a?', (S) => Q(S.a.some((x) => /^rapid/.test(x)) ? 'split on the rapid' : 'whats the payout split'), 'profit split|what percent do i keep|mffu cut|how much of a payout is mine|my share of payouts|split on ~acct|percentage mffu takes|how much does mffu take|do i keep all of it'],
    ['pay.count', 'count', '', async () => { const R = await rules('atlas'); return R ? out(`${n0(R.pay.max_payouts)} sim payouts on a Builder, then MFFU moves it to a live account.`, R.src, 'payouts') : null; }, 'how many payouts until i go live|how many payouts before mffu moves me to live|number of sim payouts allowed|payouts left before live|when do i get a live account|how many times can i get paid on sim'],
    ['pay.often', 'count', 'a?', (S) => Q(`how often can i take a payout${S.a.some((x) => /^rapid/.test(x)) ? ' on the rapid' : ''}`), 'how often can i take a payout|days between payouts|how long between withdrawals|payout frequency|how soon can i withdraw again|payout cycle|can i take payouts every day|time between payouts'],
    ['pay.sofar', 'money', '', () => Q('how much real money so far'), 'how much have we been paid so far|total payouts received|real money made|have i gotten any payouts|how much cash has mffu paid me|did we ever get a payout|money in my pocket from trading|total withdrawn'],
    ['pay.best', 'percent', 'a?', () => Q('does the best day rule apply to atlas'), 'best day rule|consistency rule|how big can my best day be|does the consistency rule apply to ~acct|biggest day limit|can one day be too big|50 percent rule'],
    ['pay.rules', 'text', 'a?', (S) => Q(`payout rules for ${S.a.includes('zlarior') ? 'the 50k' : S.a.some((x) => /^rapid/.test(x)) ? 'the rapid' : 'atlas'}`), 'payout rules for ~acct|what are the payout conditions|requirements for a payout|payout terms|how do payouts work|what do i need to qualify for a payout|payout rules'],
    ['pay.net', 'money', 'a?', (S, t) => Q(t), 'if i take 1000 how much do i get|how much of 500 lands in my bank|after the split what is 1000|what do i keep from 1000 payout'],
    ['tax.rate', 'percent', '', async () => { const p = await get('business/plan.json'), t = num(obj(p).tax); return t ? out(`Put ${n0(t * 100)}% of every payout away for taxes. ATLAS's first $250 is $200 to you, so ${usd(200 * t)} of it.`, from('The money plan', p.date), 'plan') : null; }, 'how much do i put away for taxes|tax pot percent|what do i save for the irs|how much of a payout goes to tax|tax set aside|percentage for taxes'],
    /* the clocks */
    ['clock.when', 'date', 'a?', async (S) => { const W = await world(); if (!W.clock.length) return null; const l = S.a.length ? W.rows.filter((r) => S.a.includes(r.key)).map((r) => { const c = W.clock.find((x) => x.names.some((y) => y === r.name || (r.key === 'atlas' && /^ATLAS/.test(y)))); return c ? `${r.name} needs a trade by ${dn(c.date)}.` : ''; }).filter(Boolean) : W.clock.map((c) => `${needs(c)} (${c.names.join(', ')})`); return l.length ? out(`${l.join(' ')} That is MFFU's 7-day rule.`, goalSrc(W), 'accounts') : null; }, 'when do the accounts have to trade by|when does ~acct need a trade|7 day rule deadline|trade deadline for ~acct|last day to trade ~acct|when does ~acct expire|inactivity deadline|by when do we need a trade|when do we lose the accounts for not trading|when does the clock run out'],
    ['clock.first', 'which', '', async () => { const W = await world(), c = W.clock[0]; return c ? out(`First: ${c.names.join(' and ')}, by ${dn(c.date)}.${W.clock[1] ? ` Then ${W.clock[1].names.join(', ')} by ${dn(W.clock[1].date)}.` : ''}`, goalSrc(W), 'accounts') : null; }, 'which account needs a trade first|which account expires first|which one runs out first|first account that has to trade|who is due first|which accounts are due monday'],
    ['clock.rule', 'count', '', () => Q('how many days does mffu give me without a trade'), 'what is the 7 day rule|how many days without a trade|how long can an account sit idle|inactivity rule|what happens if we dont trade|how long before mffu closes an idle account|do i have to trade every week'],
    ['keep.when', 'time', '', async (S, t0) => { if (/ after (mon|tue|that|this)/.test(plain(t0))) return null; const W = await world(), w = W.week.find((x) => /keep-?alive/i.test(x.what + ' ' + x.why)), t = w && (/\bbefore (\d{1,2}:\d\d [AP]M)/.exec(w.what) || [])[1]; return w ? out(`The next keep-alive is ${dn(w.date)}${t ? `. Start the bot ${botStart(t, w.date, W.t).full}` : ''}. One micro on each account that needs it.`, goalSrc(W), 'accounts') : null; }, 'when is the keep alive|what time is the keep alive|keepalive cutoff|when do the keep alive trades run|next keepalive|what time does the pc have to be on|keep alive day|cutoff time monday|when does the pc need to be on by'],
    ['keep.size', 'count', '', async () => { const W = await world(), s = JSON.stringify(W.week.map((x) => x.what + ' ' + x.why)), m = /(\d+|one)[ -](MNQ|micro|contract)/i.exec(s); return out(`1 micro (MNQ) per account${m ? '' : ''}, only to keep the account open. It is the one trade allowed while trading is off.`, goalSrc(W), 'accounts'); }, 'how big are the keep alive trades|size of the keep alive|how many contracts on the keep alive|what does the keep alive trade do|keepalive size'],
    /* odds */
    ['odds.good', 'percent', 'a?', odds(false), 'odds ~acct passes|chance ~acct pays out|will ~acct pass|how likely is ~acct to pass|~acct payout odds|probability of a payout|whats the shot of ~acct making it|chance we get paid in january|likelihood ~acct gets funded|do you think ~acct passes'],
    ['odds.lose', 'percent', 'a?', odds(true), 'odds we lose ~acct|chance ~acct blows|how likely is ~acct to blow up|probability ~acct fails|risk of losing ~acct|will ~acct blow|likelihood ~acct gets blown|chance ~acct dies first'],
    ['odds.best', 'which', '', oddsRank(true), 'which account is most likely to pass|best odds of passing|which eval has the best chance|which one do you think passes|highest chance account'],
    ['odds.worst', 'which', '', oddsRank(false), 'which account is least likely to pass|worst odds of passing|which eval has the worst chance|lowest chance to pass|which one probably wont pass'],
    ['odds.sure', 'text', '', () => Q('how sure are you about those odds'), 'how sure are you about the odds|can i trust those odds|how good are these estimates|are the odds real|how do you know the chances'],
    ['odds.bad', 'text', '', () => Q('whats the bad case'), 'whats the bad case|worst case scenario|what if it goes wrong|what if the market is bad|downside plan|how bad could it get'],
    /* plan and money */
    ['plan.month', 'money', 'a?', async (S) => { const W = await world(), p = await get('business/atlas_only.json'), A = obj(obj(p).rows), r = W.rows.find((x) => x.key === S.a[0]); if (!r || r.key === 'atlas') return Q('how much could we make a month'); const at = (m) => obj(Object.values(obj(obj(A[m]).accounts)).find((x) => x.name === r.name)).usd_6m, g = at('H2'), b = at('REF'); if (num(g) == null) return null;
      return out(`${W.paused ? 'Nothing while trading is off. ' : ''}${r.name}: about ${usd(g)} in the first 6 months, ${usd(g / 6)} a month, before tax, if ATLAS trades it from ${dn(p.from)} in a market like late 2026${num(b) != null ? `; ${usd(b)} over 6 months in one like 2021-25` : ''}. An estimate, not a promise.`, from('The ATLAS-only estimate', p.made), 'plan'); }, 'how much could we make a month|monthly income estimate|what would ~acct make a month|expected monthly profit|how much per month from ~acct|how much money a month is realistic|monthly forecast for ~acct|what do we make each month with just ~acct'],
    ['plan.now', 'text', '', () => Q('whats the money plan'), 'whats the money plan|plan for january|whats the plan|what happens after the first payout|the road ahead|big picture plan|what is our strategy for money'],
    ['plan.next', 'which', '', () => Q('whats the next big date'), 'next big date|next important step|whats the next milestone|what is coming up|key dates'],
    ['plan.decide', 'text', '', () => Q('what decisions are waiting on me'), 'what decisions are waiting on me|what do you need from me|anything i have to say yes to|open decisions|what is waiting for my yes'],
    ['money.spent', 'money', '', () => Q('what did i spend on accounts so far'), 'what did i spend on accounts|total spent on evals|how much have i put into prop firms|money out so far|how much have the evals cost me|how much did i invest in mffu|what am i in for'],
    ['money.net', 'money', '', async () => { const x = await Q('what did i spend on accounts so far'), m = x && /^\$([\d,.]*\d)/.exec(x.text), y = await Q('how much real money so far'), z = y && /paid you \$([\d,.]*\d)/.exec(y.text); if (!m || !z) return null; const v = +z[1].replace(/,/g, '') - +m[1].replace(/,/g, ''); return { ...x, text: `${usd2(v, true)} so far: $${z[1]} paid out to you, $${m[1]} spent on evals.` }; }, 'am i up or down for real|net real money|did i make back what i spent|real profit after costs|are we in the hole|overall real money in and out|am i profitable'],
    ['price.r50', 'money', '', async () => { const p = await get('business/plan.json'), v = num(obj(obj(p).prices).rapid_eod50k); return v ? out(`Rapid EOD 50K: ${usd2(v)}, paid once.`, from('Your prices (the money plan file)', p.date), 'ledger') : null; }, 'price of a ~r50|how much is the ~r50|~r50 price|what does a ~r50 cost'],
    ['price.eval', 'money', 'a?', (S) => Q(S.a.includes('zlarior') ? 'price of a 50k' : S.a.some((x) => /^rapid/.test(x)) ? 'how much does a rapid cost' : S.a.length || S.any25 ? '25k price' : 'how much is an eval'), 'how much does ~acct cost|price of ~acct|what do evals cost|cost of another eval|how much is a new ~acct|eval price|what did ~acct cost me|how much to buy ~acct|price for a new account'],
    ['kalshi.now', 'money', '', () => Q('is the kalshi bot making money'), 'is kalshi making money|kalshi profit|how is the kalshi bot doing|kalshi results|kalshi win rate|how many kalshi bets won|kalshi paper trading|did kalshi win'],
    ['picks', 'text', '', () => Q('any stock picks tonight'), 'any stock picks|what should i buy says spider|spider picks|stock ideas from the brain|new picks'],
    /* the bots */
    ['bot.on', 'yesno', 'a?', (S) => Q(`is ${S.a.includes('atlas') ? 'atlas' : 'lit'} on`), 'are the bots on|is ~acct trading|is the bot running|are we trading right now|bots on or off|is ~acct running|is ~acct paused|bots live'],
    ['bot.why', 'why', '', () => Q('why is trading off'), 'why is trading off|why are the bots off|why arent we trading|why did the bots stop|reason for the pause|why no trades'],
    ['bot.back', 'date', '', () => Q('when does trading start again'), 'when does trading start again|when are the bots back|when do we trade again|how long is trading paused|when does the pause end|restart date|when does ~acct trade again'],
    ['bot.how', 'text', 'a?', (S) => Q(`how does ${S.a.includes('atlas') ? 'atlas' : 'lit'} work`), 'how does ~acct work|explain ~acct strategy|what is ~acct looking for|what does ~acct trade|entry rules for ~acct|~acct edge|describe the ~acct setup|when does ~acct enter'],
    ['bot.diff', 'text', '', () => Q('whats the difference between lit and atlas'), 'difference between ~acct and ~acct|~acct vs ~acct strategy|how are the bots different|which bots do we have|what bots are there|what are the bots looking for'],
    ['bot.stop', 'text', 'a?', (S) => (S.a.includes('atlas') ? null : litDoc('stop')), 'where does the stop go|where does ~acct put the stop|how is the stop placed|stop loss rule|how big are the stops|stop placement|how far is the stop'],
    ['bot.target', 'text', '', (S) => (S.a.includes('atlas') ? null : litDoc('target', [1, 2])), 'where is the target|take profit rule|how does ~acct pick the target|when does ~acct take profit|profit target of the bot|how far does it aim|exit rule for winners'],
    ['bot.size', 'money', '', (S) => (S.a.includes('atlas') ? null : litDoc('size', [0, 2])), 'how much does ~acct risk per trade|risk per trade|how many micros does ~acct trade|position size rule|how is size decided|dollars at risk each trade|bet size per trade'],
    ['bot.manage', 'text', '', (S) => (S.a.includes('atlas') ? null : litDoc('managing', [0, 1])), 'when does the stop go to breakeven|how does ~acct manage a trade|breakeven rule|what is the 15 minute check|does ~acct trail the stop'],
    ['bot.weekstop', 'text', '', () => litDoc('loss rules', [0, 1]), 'monday rule|what happens after two losses|weekly stop rule|does ~acct cut size after losses|loss rules'],
    ['bot.hours', 'time', '', (S) => (S.a.includes('atlas') ? null : Q('what hours does lit enter')), 'what hours does ~acct trade|what time does ~acct start|when does ~acct look for trades|trading window|how early does ~acct start|does ~acct trade overnight|last entry time'],
    ['bot.flat', 'time', '', () => Q('what time do the bots get flat'), 'what time do the bots get flat|when do the bots close everything|what time do we close out|latest a trade can be open|end of day exit time|when does mffu force close'],
    ['bot.news', 'yesno', '', () => Q('do the bots stop for news'), 'do the bots stop for news|do we trade ~rel|does ~acct sit out ~rel|are trades blocked on news|do the bots avoid news|trading through news'],
    ['bot.lasttrade', 'date', 'a?', (S) => Q(S.a.includes('atlas') ? 'last trade on atlas' : S.a.length ? 'when did lit last trade' : 'what was the last trade'), 'when was the last trade|last trade on ~acct|when did ~acct last trade|most recent trade|latest fill|how did the last trade go'],
    ['bot.losing', 'why', '', (S) => S.a.includes('atlas') ? null : Q('why does lit keep losing'), 'why does ~acct keep losing|what is wrong with ~acct|why is ~acct bad lately|reason ~acct is losing|~acct losing streak explained'],
    ['bot.paper', 'yesno', '', () => Q('are we live or on paper'), 'are we live or on paper|is this real money|is it a simulation|are these sim accounts|paper trading or real'],
    ['bot.other', 'text', '', () => Q('is lit any good in 2021 to 2025'), 'does ~acct work in older years|how did ~acct do from 2021 to 2025|is ~acct good in other markets|does the edge hold in past years'],
    /* the week: per */
    ['week.pnl', 'money', 'a?per', (S) => Q(`${S.a.length ? `how did ${{ zlarior: 'the 50k', atlas: 'atlas', fresh25: 'the 25k #2', rapid1: 'the rapid', rapid2: 'rapid 2' }[S.a[0]]} do` : 'are we up or down'} ${/last/.test(S.per || '') ? 'last' : 'this'} week`), 'are we up or down this week|how did the week go|pnl ~per|how much did we lose ~per|how much did ~acct make ~per|week result|did we make money ~per|weekly profit|how bad was ~per|total for the week'],
    ['week.count', 'count', 'per', wk((w, l) => `${l}: ${plural(w.totals.n, 'live trade')}, ${n0(w.totals.wins)} won, ${n0(w.totals.losses)} lost, ${n0(w.totals.flat)} about flat.`), 'how many trades ~per|number of trades ~per|how many trades did we take ~per|how many losing trades ~per|how many winners ~per|trade count for the week|how many wins ~per'],
    ['week.worst', 'which', 'per', wk((w, l) => { const L = all(w).sort((a, b) => a.usd - b.usd), t = L[0], same = t ? [...new Set(L.filter((x) => x.usd === t.usd).map((x) => x.acct))] : []; return !t ? `${l}: no trade was closed, so there is no worst one.` : t.usd >= 0 ? `${l}: no losing trade.` : `${l}, the worst trade: ${usd2(t.usd, true)} on ${same.join(', ')}, ${dn(t.day)} at ${t.in_hm} ET (${t.bot}).`; }), 'worst trade ~per|biggest loss ~per|largest losing trade ~per|which trade hurt most ~per|most painful trade'],
    ['week.best', 'which', 'per', wk((w, l) => { const t = all(w).sort((a, b) => b.usd - a.usd)[0]; return !t ? `${l}: no trade was closed, so there is no best one.` : t.usd <= 0 ? `${l}: no winning trade. The smallest loss was ${usd2(t.usd, true)} on ${t.acct}, ${dn(t.day)}.` : `${l}, the best trade: ${usd2(t.usd, true)} on ${t.acct}, ${dn(t.day)} at ${t.in_hm} ET (${t.bot}).`; }), 'best trade ~per|biggest win ~per|largest winner ~per|top trade ~per'],
    ['week.reject', 'count', 'per', wk((w, l) => `${l}: ${n0(w.totals.setups_rejected)} setups turned down: ${arr(obj(w.rejected).why).map((x) => `${x.n} ${x.why}`).join(', ')}.`), 'how many setups were rejected ~per|setups turned down ~per|setups skipped ~per|why did ~acct skip trades ~per|passed on how many setups'],
    /* research */
    ['res.versions', 'count', '', () => fnd((j) => `${n0(j.n_variants_total)} versions of ${n0(j.tested)} public strategies were run. ${n0(j.survived)} survived.`), 'how many versions did we run|total variants tested|how many variations were tried in the foundry|number of versions tested|how many runs in total'],
    ['res.count', 'count', '', () => fnd((j) => `${n0(j.tested)} public strategies tested (${n0(j.n_variants_total)} versions). ${n0(j.survived)} survived all the tests.`), 'how many strategies did we test|number of public strategies tested|how many strategies survived|did any public strategy work|foundry results|how many passed the foundry|any winners in the strategy tests'],
    ['res.miss', 'which', '', () => Q('what happened with the public strategies'), 'closest strategy to passing the foundry|nearest miss|best public strategy we tested|which strategy almost worked'],
    ['res.reject', 'text', '', () => Q('what was rejected lately'), 'what was rejected lately|latest rejected ideas|what ideas failed|which ideas got killed|recent failed tests|what did not work'],
    ['res.hour', 'text', '', () => Q('best time of day for lit'), 'best time of day to trade|best hour for ~acct|which hours are best|what time of day works best'],
    /* order flow */
    ['of.control', 'which', '', () => Q('who was in control'), 'who was in control|were buyers or sellers winning|buyers or sellers|who won the session|which side was stronger|aggressive buyers or sellers'],
    ['of.value', 'text', '', () => Q('where was the poc'), 'where was the poc|value area|point of control|value area high and low|most traded price|where did most volume trade|fair value yesterday|top of value|bottom of value'],
    ['of.absorb', 'text', '', () => Q('any absorption'), 'any absorption|where was absorption|where did buyers absorb|who absorbed'],
    ['of.poor', 'yesno', '', () => Q('was the high a poor high'), 'was the high a poor high|unfinished auction|poor low|any unfinished business|weak high'],
    ['of.delta', 'percent', '', () => Q('does delta carry over to the next day'), 'does delta carry over|does the delta predict tomorrow|is delta useful for the next day|delta follow through'],
    ['of.cvd', 'text', '', () => Q('how did cvd look the last hour'), 'cvd in the last hour|cumulative delta into the close|was there a cvd divergence|did cvd agree with price'],
    ['of.poctouch', 'percent', '', hub('orderflow', 'orderflow', 'Order-flow brain', (j) => { const r = arr(j.today).find((x) => /^Magnet: POC/.test(x.k)); return r ? `The last ${r.k.replace('Magnet: ', '')} was the magnet: ${r.v}.` : null; }), 'does price come back to the poc|how often is the poc touched again|poc retest odds|chance the poc gets hit'],
    /* the hubs */
    ['vix', 'count', '', () => Q('whats the vix'), 'whats the vix|vix level|fear index|where is volatility|is the vix high|vix right now|current vix'],
    ['vxn', 'count', '', () => Q('vxn'), 'whats the vxn|vxn level|nasdaq volatility index|nq vix'],
    ['vol.day', 'count', '', () => Q('how big a day should i expect'), 'how big a day should i expect|expected range|how far will nq move today|how many points will we move|predicted range|size of the next day|expected move'],
    ['vol.avg', 'count', '', hub('liquidity', 'liquidity', 'Liquidity map', (j) => (num(j.adr) != null ? `NQ's average daily range is about ${n0(j.adr)} points over the last 20 days (${usd(j.adr * 2)} on 1 micro).` : null)), 'average daily range|typical daily range|how much does nq move on a normal day|average nq day|usual range for nq|adr|mean range lately|20 day average range'],
    ['vol.atr', 'count', '', async () => { const j = await get('nq/brief.json'), v = num(obj(obj(j).market).atr_pts); return v ? out(`The daily ATR is ${n0(v, 1)} points (14 days).`, from('The morning brief', j.built_at), 'vol') : null; }, 'whats the atr|daily atr|atr right now|average true range'],
    ['vol.term', 'text', '', () => Q('what does the vol weather look like'), 'vol weather|is the market calm or wild|volatility forecast|is it quiet out there|how nervous is the market|vix curve|contango or backwardation'],
    ['gamma.now', 'yesno', '', () => Q('is gamma positive'), 'whats the gamma|is gamma positive or negative|dealer gamma|gex reading|gamma level|are dealers long gamma'],
    ['gamma.streak', 'count', '', hub('gamma', 'gamma', 'Gamma field', (j) => `Gamma has been ${j.streak.sign} ${plural(j.streak.days, 'day')} in a row.`), 'how many days has gamma been positive|gamma streak|how long has gamma been positive|days in a row gamma'],
    ['gamma.range', 'count', '', hub('gamma', 'gamma', 'Gamma field', (j) => `After a gamma reading like this, NQ's next day usually ranged ${n0(j.next_range.lo)} to ${n0(j.next_range.hi)} points, ${n0(j.next_range.mid)} in the middle.`), 'range after a gamma day like this|what does gamma say about tomorrows range|usual move with this gamma'],
    ['dix', 'percent', '', () => Q('dark pool index'), 'dark pool index|dix|are dark pools buying|dark pool buying'],
    ['liq.stops', 'text', '', () => Q('where are the stops sitting'), 'where are the stops sitting|where is liquidity|liquidity pools|where are stop orders resting|magnets above and below'],
    ['liq.above', 'count', '', () => Q('nearest level above'), 'nearest level above|next resistance|first level up|what is above us|closest resistance'],
    ['liq.below', 'count', '', () => Q('nearest level below'), 'nearest level below|next support|first level down|what is under us|closest support'],
    ['liq.draw', 'text', '', () => Q('where do dealers want price'), 'where do dealers want price|most likely target|draw on liquidity|where is price being pulled|which level gets hit next'],
    ['day.onh', 'percent', '', () => Q('will the overnight high get hit'), 'will the overnight high get hit|chance overnight high gets taken|overnight high odds|do we take out the overnight high'],
    ['day.onl', 'percent', '', hub('dayplan', 'market', 'Day plan', (j) => { const r = row(j, 'Overnight low taken'); return r.v ? `The overnight low gets taken ${r.v} of the time in that session (${r.why.split(';')[0]}). For ${dn(String(j.asof).slice(0, 10))}, the newest plan.` : null; }), 'will the overnight low get hit|chance overnight low gets taken|overnight low odds|do we sweep the overnight low'],
    ['day.gap', 'percent', '', () => Q('gap fill odds'), 'gap fill odds|will the gap fill|chance the gap closes|how often do gaps fill'],
    ['day.regime', 'text', '', () => Q('trend or chop'), 'trend or chop|trend day or range day|is it going to be choppy|market regime|are we trending'],
    ['day.dir', 'text', '', () => Q('direction for tomorrow'), 'direction for tomorrow|which way is nq going|up or down tomorrow|will the market go up|bullish or bearish|bias for the next session'],
    ['day.twins', 'text', '', () => Q('what did the look alike days do next'), 'what did the look alike days do next|days like today|similar days in the past|twin days result'],
    ['brain.score', 'percent', '', () => Q('how accurate is the brain overall'), 'how accurate is the brain|brain track record|how often are the forecasts right|hit rate of the brain|how good are your predictions'],
    ['brain.last', 'text', '', () => Q('did the brain get it right last time'), 'did the brain get it right last time|last grade for the brain|how did the last forecast do|brain result last session'],
    ['spiders', 'text', '', () => Q('what did the spiders find'), 'what did the spiders find|spider signals|newest finding from the spiders|spider news'],
    ['nq.last', 'money', '', () => Q('last nq price'), 'last nq price|where is nq|nq right now|nasdaq futures price|what is nq trading at|nq quote|price of nq'],
    ['nq.prior', 'text', 'per', async () => { const j = await get('nq/brief.json'), p = obj(obj(obj(j).market).prior_day); return num(p.high) != null ? out(`${dn(p.day)}, the newest full day on file: high ${n0(p.high, 2)}, low ${n0(p.low, 2)}, close ${n0(p.close, 2)}, a range of ${n0(p.high - p.low, 2)} points.`, from('The morning brief (NQ futures)', j.built_at), 'desk') : null; }, 'high and low ~per|prior day high|previous day low|where did nq close ~per|last session range|high of the last day|~per high|~per low|nq close ~per'],
    ['nq.pwh', 'text', 'per', async () => { const j = await get('nq/brief.json'), L = arr(obj(obj(j).market).levels), h = L.find((x) => x.name === 'PWH'), l = L.find((x) => x.name === 'PWL'); return h && l ? out(`Last week's high is ${n0(h.price, 2)}, its low ${n0(l.price, 2)}.`, from('The morning brief (NQ futures)', j.built_at), 'desk') : null; }, 'prior week high|~per high and low for nq|weekly high|previous week low|pwh|highest price nq hit ~per|weekly low|high of ~per'],
    ['nq.overnight', 'text', '', () => Q('overnight move'), 'overnight move|what did nq do overnight|globex move|how was the night session'],
    ['nq.open', 'yesno', '', () => Q('is the market open right now'), 'is the market open|are futures trading right now|market open or closed|is the market closed today'],
    ['nq.opens', 'date', '', () => Q('when does the market open'), 'when does the market open|next market open|when do futures open again|what time does the market open sunday'],
    ['nq.es', 'which', '', () => Q('nq vs es who led'), 'nq vs es|did nq or es lead|which index was stronger|nasdaq against the sp500'],
    ['data.fresh', 'date', '', () => Q('is our data fresh'), 'is our data fresh|how old is the data|price data up to date|when was the data updated|is the market data stale|data health'],
    /* rates */
    ['rate.y', 'percent', 'y', hub('rates', 'rates', 'Rates & Fed (Treasury)', (j, S) => { const m = arr(j.mats).findIndex((x) => { const p = /(\d+) (Mo|Yr)/i.exec(x); return p && S.y === p[1] + (p[2].toLowerCase() === 'mo' ? 'm' : 'y'); }), c = arr(arr(j.curve).slice(-1)[0]), v = m >= 0 ? num(c[m + 1]) : null; return v == null ? null : `The ${S.y.replace(/(\d+)(.)/, (_, a, b) => `${a}-${b === 'y' ? 'year' : 'month'}`)} Treasury yields ${n0(v, 2)}% (${dn(c[0])}).`; }), '~mat|whats the ~mat|~mat yield|where is the ~mat trading|~mat right now|rate on the ~mat|how much does the ~mat pay|~mat treasury'],
    ['rate.fedrange', 'percent', 'ev?', hub('rates', 'rates', 'Rates & Fed', (j) => `The Fed's range is ${String(j.fomc.range).replace(/%?$/, '%')}. It ${j.fomc.action} rates on ${dn(j.fomc.latest)}. Next decision ${dn(j.fomc.next)}. The 10-year yields ${n0(j.summary.y10, 2)}%, the 2-year ${n0(j.summary.y2, 2)}%.`), 'whats the ~rel rate|where are interest rates|~rel funds rate|current interest rate|what did the ~rel do last|did the ~rel raise or cut|when did the ~rel last change rates|last ~rel decision|when did rates last move|what are rates at'],
    ['rate.fednext', 'date', 'ev?', hub('rates', 'rates', 'Rates & Fed', (j) => `The next Fed decision is ${dn(j.fomc.next)} at 2:00 PM ET.`), 'when does the ~rel meet|next ~rel decision|next rate decision|when is the next ~rel|~rel date|when do they decide on rates|when is powell talking|~rel meeting date'],
    ['rate.curve', 'yesno', '', () => Q('is the curve inverted'), 'is the curve inverted|yield curve|shape of the curve|curve inversion|is the yield curve normal|flat or steep curve'],
    ['rate.s210', 'count', '', hub('rates', 'rates', 'Rates & Fed (Treasury)', (j) => `The gap between the 10-year and the 2-year is ${n0(j.summary.s210)} basis points (${n0(j.summary.y10, 2)}% against ${n0(j.summary.y2, 2)}%).`), 'spread between the ~mat and the ~mat|2s10s|ten two spread|gap between the 2 and 10 year|yield spread|how far apart are the ~mat and ~mat'],
    ['rate.month', 'yesno', 'per', hub('rates', 'rates', 'Rates & Fed (Treasury)', (j, S) => `The 10-year is ${j.summary.bp10_mo >= 0 ? 'up' : 'down'} ${n0(Math.abs(j.summary.bp10_mo))} basis points in a month and ${j.summary.bp10_wk >= 0 ? 'up' : 'down'} ${n0(Math.abs(j.summary.bp10_wk))} on the week, at ${n0(j.summary.y10, 2)}%.`), 'did yields go up ~per|are rates rising|how much did yields move ~per|yield change ~per|are treasury yields falling|which way are rates going'],
    /* earnings */
    ['earn.next', 'which', '', () => Q('when is the next big earnings'), 'when is the next big earnings|who reports next|next earnings|upcoming earnings|which company reports first|earnings calendar'],
    ['earn.when', 'date', 'co', hub('earnings', 'earnings', 'Earnings radar', (j, S) => { const c = arr(j.cos).find((x) => x.tick === S.co); return c && c.next ? `${c.name} reports around ${dn(c.next)}, ${c.bell === 'after' ? 'after the close' : 'before the open'} (${c.next_label}, not confirmed).` : null; }), 'when does ~co report|~co earnings date|next ~co earnings|when is ~co|~co reports when|date of ~co earnings|when do ~co numbers come out'],
    ['earn.last', 'count', 'co', hub('earnings', 'earnings', 'Earnings radar', coMove), 'what did nq do after ~co|nq after the last ~co report|how did the market react to ~co|last ~co earnings move|what happened when ~co reported|did nq drop after ~co'],
    ['earn.usual', 'count', 'co', hub('earnings', 'earnings', 'Earnings radar', coMove), 'how much does ~co move nq|usual nq move on ~co earnings|average move after ~co|how big is ~co for nq|does nq go up after ~co|typical ~co reaction'],
    ['earn.weight1', 'percent', 'co', hub('earnings', 'earnings', 'Earnings radar', (j, S) => { const c = arr(j.cos).find((x) => x.tick === S.co); return c && num(c.weight) != null ? `${c.name} is about ${n0(c.weight, 1)}% of the Nasdaq-100 (weights of ${dn(j.summary.weight_asof)}).` : null; }), 'how much of nq is ~co|~co weight in nq|what percent of the nasdaq is ~co|~co share of the index'],
    ['earn.weight', 'percent', '', () => Q('how much of nq is big tech'), 'how much of nq is big tech|weight of the big 8|mag 7 weight in nq|what percent of nasdaq is the big names'],
    ['earn.all', 'count', '', hub('earnings', 'earnings', 'Earnings radar', (j) => `NQ moves about ${n0(j.summary.abs_pts)} points (${n0(j.summary.abs_pct, 2)}%) on average the day after a big-8 report, against ${n0(j.summary.base.abs_pts)} on any other day.`), 'how much does nq move on earnings|usual move on earnings days|are earnings days bigger|average earnings reaction'],
    ['earn.most', 'which', '', hub('earnings', 'earnings', 'Earnings radar', (j) => { const l = arr(j.cos).slice().sort((a, b) => b.abs_pct - a.abs_pct); return l.length ? `${l[0].name} moves NQ the most: about ${n0(l[0].abs_pct, 2)}% (${n0(l[0].abs_pts)} points) the day after. The least: ${l[l.length - 1].name}, ${n0(l[l.length - 1].abs_pct, 2)}%.` : null; }), 'which company moves nq the most|biggest earnings mover|whose earnings matter most|which stock swings nq the hardest'],
    /* news */
    ['news.when', 'date', 'ev', (S) => (S.ev === 'fomc_min' ? Q('what time do the fed minutes drop') : S.ev === 'claims' || S.ev === 'ism' ? hub('events', 'calendar', 'Event clock', (j) => { const e = arr(j.events).find((x) => x.kind.indexOf(S.ev) === 0 && x.date >= day()); return e ? `${e.title}: ${dn(e.date)} at ${t12(e.time)}.` : null; })(S) : Q(`when is ${{ cpi: 'cpi', nfp: 'nfp', ppi: 'ppi' }[S.ev] || 'cpi'}`)), 'when is ~rel|next ~rel|what day is ~rel|what time is ~rel|~rel date|when does ~rel come out|when do they release ~rel|~rel release time|what time does ~rel drop'],
    ['news.last', 'percent', 'ev', (S) => (S.ev === 'cpi' && S.core ? hub('crawler', 'scout', 'Scout (official releases)', (j) => { const c = obj(obj(obj(j.facts).hunter).core); return num(c.yoy) != null ? `Core CPI, without food and energy: ${n0(c.yoy, 1)}% over the year.` : null; })(S) : S.ev === 'cpi' ? Q('last cpi number') : S.ev === 'nfp' ? Q('last payrolls') : null), 'last ~rel number|what did ~rel come in at|~rel right now|latest ~rel|how high is ~rel|what was ~rel|current ~rel rate|is ~rel going up'],
    ['news.unemp', 'percent', '', () => Q('unemployment rate'), 'unemployment rate|how high is unemployment|percent of people without work|jobless rate|latest unemployment number'],
    ['news.move', 'count', 'ev', hub('events', 'calendar', 'Event clock', (j, S) => { const e = EV[S.ev], r = e && obj(j.reactions)[e[0]]; return r && num(r.m5) != null ? `On ${e[1]}, NQ usually moves about ${n0(r.m5)} points in the first 5 minutes and ${n0(r.m60)} in the first hour (${n0(r.n)} past releases).` : null; }), 'how much does nq move on ~rel|usual ~rel reaction|how wild is nq on ~rel|average move on ~rel|~rel volatility|what does ~rel do to nq|points on ~rel|how violent is ~rel|typical swing for ~rel'],
    ['news.next', 'which', '', cal((l) => { const b = l.filter((e) => e.impact === 'high'); return b[0] ? `Next big one: ${ev1(b[0])}.${b[1] ? ` Then ${ev1(b[1])}.` : ''}` : null; }), 'whats the next big news|next red folder|next high impact event|next release that matters|what news is coming|upcoming economic data'],
    ['news.today', 'text', '', cal((l) => span(l, day(), day(), 'today')), 'any news today|is there news today|what is on the economic calendar today|any releases today'],
    ['news.week', 'text', 'per', cal((l, S) => { const wd = (new Date(day() + 'T12:00:00Z').getUTCDay() + 6) % 7, m = addDays(day(), (/next/.test(S.per || '') ? 7 : 0) - wd); return span(l, m, addDays(m, 6), /next/.test(S.per || '') ? 'next week' : 'this week'); }), 'news ~per|releases ~per|economic calendar ~per|what data comes out ~per'],
    /* agency */
    ['ag.leads', 'count', '', async () => { const h = await hot(); return h ? out(`${n0(h.j.n)} leads${h.hot ? `, ${n0(h.hot)} of them hot` : ''}. ${n0(obj(h.j.pipe).called)} called so far.`, h.src, 'agencyhq') : null; }, 'how many leads do we have|number of leads|size of the lead list|total leads|how many businesses are on the list'],
    ['ag.hot', 'count', '', async () => { const h = await hot(); return h && h.hot ? out(`${n0(h.hot)} hot leads, of ${n0(h.j.n)}.`, h.src, 'agencyhq') : null; }, 'how many hot leads|number of hot leads|how many good leads|best leads count|how many leads are ready to call'],
    ['ag.called', 'count', '', () => Q('how many have we called'), 'how many leads have we called|how many calls have i made|calls made so far|did we call anyone yet|leads contacted|how many are left to call'],
    ['ag.first', 'which', '', () => Q('who should i call first'), 'who should i call first|best lead to call|top lead|which business do i call|next lead to call'],
    ['ag.price', 'money', '', () => Q('how much do we charge for a site'), 'how much do we charge for a site|website price|what do our packages cost|price list|what does a client pay|cost of a website|our prices|agency pricing'],
    ['ag.starter', 'money', '', () => Q('how much is a starter site'), 'how much is the starter|starter package price|cheapest website we sell|entry package cost|basic site price'],
    ['ag.engine', 'money', '', () => Q('what does the call engine cost'), 'call engine price|how much is the call engine|cost of the call engine package'],
    ['ag.3d', 'money', '', () => Q('how much is the 3d one'), 'how much is the 3d site|3d website price|signature package cost|most expensive site|price for the 3d tour'],
    ['ag.monthly', 'money', '', offer((j) => arr(j.packages).map((p) => `${p.name} ${usd(p.monthly)} a month`).join(', ') + '.'), 'monthly fee for a client|what do clients pay per month|monthly on the starter|recurring price|how much is the monthly plan|whats the monthly on a site'],
    ['ag.deposit', 'money', '', () => Q('deposit on a starter site'), 'deposit on a site|how much do they pay upfront|upfront on the starter|how much down to begin|what do i collect first|money before we start the site|down payment for a website'],
    ['ag.noup', 'money', '', () => Q('no money upfront option'), 'no money upfront option|can they pay monthly only|zero down deal|site with nothing down|monthly only plan'],
    ['ag.time', 'count', '', offer((j) => arr(j.packages).map((p) => `${p.name}: ${plural(p.days, 'day')}`).join(', ') + '.'), 'how long does a website take|days to build a site|how fast can we deliver a site|delivery time for the starter|turnaround on a site|when would a site be ready'],
    ['ag.care', 'text', '', () => Q('what comes with the care plan'), 'what comes with the care plan|care plan includes|what do clients get every month|maintenance plan'],
    ['ag.gbp', 'money', '', () => Q('price for a google profile cleanup'), 'price for a google profile cleanup|google business profile cost|google listing service price'],
    ['ag.comm', 'money', '', () => Q('what do we pay a caller per sale'), 'what do we pay a caller per sale|caller commission|sales rep pay|commission per sale|how much does a caller make'],
    ['ag.hours', 'time', '', () => Q('what hours can i call'), 'what hours can i call|when is it legal to call leads|calling hours|what time can i start calling businesses|calling rules|how late can i call'],
    ['ag.sunday', 'yesno', 'per', () => Q('can i call people on sunday'), 'can i call on ~per|is it ok to call leads ~per|calling on weekends|are weekend calls allowed'],
    ['ag.script', 'text', '', () => Q('what do i say on a call'), 'what do i say on a call|call script|opening line for a cold call|how do i start a sales call|what do i tell a lead'],
    ['ag.sold', 'count', '', () => Q('any websites sold yet'), 'any websites sold yet|how many sites have we sold|how many clients do we have|agency revenue|first client yet|money made by the agency'],
    ['ag.demos', 'text', '', () => Q('show me the demo sites'), 'show me the demo sites|demo websites|example sites to show a client|our portfolio of sites'],
    /* pc and settings */
    ['pc.on', 'yesno', '', () => Q('is the pc on'), 'is the pc on|is my computer running|pc status|is the desktop up|is the pc off'],
    ['pc.last', 'date', '', async () => { const W = await world(); return W.rows.length && num(acctSrc(W).ms) ? out(`The PC last reported ${dn(new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(acctSrc(W).ms)))} at ${new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(acctSrc(W).ms))} ET${sinceNow(acctSrc(W).ms)}.`, acctSrc(W), 'mffu') : null; }, 'when did the pc last report|last word from the pc|when was the pc last seen|last time the computer checked in|pc last heard from'],
    ['pc.back', 'date', '', () => Q('when is the pc coming back on'), 'when is the pc coming back on|when does the computer come back|when do i turn the pc on|when is the pc back'],
    ['pc.nt', 'yesno', '', () => Q('is ninjatrader open'), 'is ninjatrader open|ninjatrader running|is nt8 connected|ninja trader status'],
    ['set.alerts', 'text', '', () => Q('how do i get alerts on my phone'), 'how do i get alerts on my phone|turn on notifications|set up push alerts|why dont i get notifications|enable alerts on iphone'],
    ['set.dark', 'text', '', () => Q('make it light mode'), 'make it light mode|switch to dark mode|change the theme|how do i change the colors|too bright make it dark'],
    ['set.widget', 'text', '', () => Q('how do i put the widget on my home screen'), 'how do i put the widget on my home screen|add the widget|home screen widget setup|accounts on my lock screen'],
    ['set.voice', 'text', '', () => Q('change your voice'), 'change your voice|pick another voice|how do i make you sound different|your voice settings'],
    ['set.night', 'text', '', () => Q('what did the night shift do'), 'what did the night shift do|night report|what happened while i slept|overnight work report'],
  ];
}

/* ================================================================ the matcher */
const KFIT = { date: ['date', 'time'], time: ['time', 'date'], money: ['money'], count: ['count', 'money', 'percent'], percent: ['percent'], which: ['which'], yesno: ['yesno', 'text', 'percent', 'date', 'count', 'money'], why: ['why', 'text'], any: null };
/* neighbours whose replies both hold the answer: being unsure between them is not being unsure */
const FAMILY = ['acct.pass acct.target acct.balance', 'acct.floor acct.room acct.mll', 'vix vxn vol.term', 'gamma.now dix', 'ag.leads ag.hot ag.called', 'clock.when clock.rule clock.first', 'res.count res.versions res.miss', 'pc.on pc.back', 'bot.on bot.why bot.back', 'day.onh day.onl', 'rate.fedrange rate.fednext', 'rate.curve rate.s210 rate.month', 'ag.starter ag.price ag.engine ag.3d', 'pay.need pay.when', 'liq.stops liq.draw', 'accts.upmost accts.downmost', 'ag.deposit ag.starter', 'earn.when earn.next', 'earn.usual earn.last', 'bot.how bot.diff', 'nq.open nq.opens', 'news.next news.today', 'pay.min pay.first pay.need', 'pay.rules pay.buffer', 'odds.best odds.worst', 'pay.sofar money.net', 'odds.sure odds.good', 'brain.score brain.last', 'accts.tight accts.roomy', 'accts.profitsum accts.all accts.roomsum'];
/* weights fitted on held-out phrasings (softmax over the facts), in the order of x in feats() */
export const W = [1.52, 1.56, 1.52, -0.81, -0.77, -0.17, 0.75, -0.51, -0.19, 1.86];
export const LIMITS = { min: 4, margin: 1.5, got: 0.6 };
export function createIndex(facts) {
  const vocab = new Set(), all = new Set(), toks = (s) => s.split(' ').filter(Boolean);
  facts.forEach((f) => f.phr.forEach((p) => toks(p).forEach((w) => { if (w[0] !== '~') { all.add(w); vocab.add(w); } })));
  Object.keys(SYN).forEach((w) => vocab.add(w)); const V = [...vocab].filter((w) => w.length > 3), VS = V.map((w) => SOUND(w)), memo = new Map();
  const fix = (w) => {
    if (vocab.has(w) || STOP.has(w) || REAL.has(w) || w.length < 4 || /\d/.test(w)) return w; if (memo.has(w)) return memo.get(w);
    const s = SOUND(w); let best = null, bd = 9, tie = false; const lim = w.length >= 8 ? 2 : 1;
    V.forEach((v, i) => { if (v[0] !== w[0] && VS[i] !== s) return; let d = dist(w, v); if (d > lim && !(VS[i] === s && d === 2)) return; d -= VS[i] === s ? 0.5 : 0; if (d < bd) { bd = d; best = v; tie = false; } else if (d === bd && concept(v) !== concept(best)) tie = true; });
    const r = best && !tie ? best : w; if (memo.size > 500) memo.clear(); memo.set(w, r); return r;
  };
  const concept = (w) => (w[0] === '~' ? w : SYN[w] || SYN[stem(w)] || stem(w));
  const words = (s) => { const o = new Set(); toks(s).forEach((w0) => { if (/^[#$%&.]+$/.test(w0)) return; const w = w0[0] === '~' ? w0 : fix(w0); if (STOP.has(w) && !TYPE_KEEP.has(w)) return; o.add(concept(w)); }); return o; };
  const FAM = new Map(); FAMILY.forEach((l, i) => l.split(' ').forEach((id) => FAM.set(id, i)));
  const P = facts.map((f) => f.phr.map((p) => ({ w: words(p) }))), df = new Map(), N = facts.length;
  P.forEach((l) => { const s = new Set(); l.forEach((p) => p.w.forEach((x) => s.add(x))); s.forEach((x) => df.set(x, (df.get(x) || 0) + 1)); });
  const idf = (x) => (x[0] === '~' ? 0.9 : df.has(x) ? Math.log(1 + N / df.get(x)) : 4.2), sum = (it) => { let t = 0; it.forEach((x) => { t += idf(x); }); return t; };
  /* what a fact scores on, per question: see W */
  function feats(q, kind, skip) {
    const Qs = sum(q), res = [], ok = KFIT[kind];
    facts.forEach((f, i) => {
      let b = 0, used = 0; const bag = new Map();
      P[i].forEach((p, j) => { if (skip && skip[0] === i && skip[1] === j) return; used++; let hit = 0; p.w.forEach((x) => { bag.set(x, (bag.get(x) || 0) + 1); if (q.has(x)) hit += idf(x); }); const t = Qs + sum(p.w), d = t ? 2 * hit / t : 0; if (d > b) b = d; });
      let cov = 0, got = 0, crit = 0, opp = 0, key = 0, miss = 0; q.forEach((x) => { if (bag.has(x)) { got += idf(x); cov += idf(x) * Math.min(1, 0.6 + 0.4 * bag.get(x) / Math.max(1, used / 3)); } else if (CRIT.has(x)) crit++; });
      if (!got) return; bag.forEach((c, x) => { if (x[0] !== '~' && c / used >= 0.6) { key++; if (!q.has(x)) miss++; } });
      for (const [a, c] of OPP) if ((q.has(a) && !q.has(c) && bag.has(c) && !bag.has(a)) || (q.has(c) && !q.has(a) && bag.has(a) && !bag.has(c))) opp++;
      res.push({ i, got: Qs ? got / Qs : 0, key: key ? 1 - miss / key : 1, b, x: [b, Qs ? cov / Qs : 0, Qs ? got / Qs : 0, key ? miss / key : 0, crit, opp, ok && ok[0] === f.kind ? 1 : 0, ok ? (!ok.includes(f.kind) && f.kind !== 'text' ? 1 : 0) : f.kind === 'date' || f.kind === 'time' ? 1 : 0, ok && f.kind === 'text' ? 1 : 0, b * b] });
    });
    return res;
  }
  /* skip = [fact, phrasing] left out (the held-out test) */
  const rank = (q, kind, skip) => { const w = W; return feats(q, kind, skip).map((r) => { let s = 0; for (let j = 0; j < w.length; j++) s += w[j] * r.x[j]; r.s = s; return r; }).sort((a, b) => b.s - a.s); };
  return { words, rank, fix, feats, fam: (a, b) => a === b || (FAM.has(facts[a].id) && FAM.get(facts[a].id) === FAM.get(facts[b].id)) };
}

export function createKnow(C) {
  const facts = table(C).map(([id, kind, slots, read, p]) => ({ id, kind, slots, read, phr: [...new Set((p + '|' + (MORE.split('\n').find((l) => l.indexOf(id + ': ') === 0) || '').slice(id.length + 2)).split('|').filter(Boolean))].map((x) => plain(x).trim()) })), X = createIndex(facts);
  const needsA = (f) => f.slots.split('?')[0].indexOf('a') === 0 && f.slots.indexOf('a?') < 0, OWN = { a: '~acct', co: '~co', ev: '~rel', y: '~mat' };
  /* the slots a fact must have, and those it cannot use: a named account, company or month is never ignored */
  function slotOk(f, S) {
    const has = (m) => f.phr.some((p) => p.indexOf(m) >= 0), acct = S.a.length || S.any25;
    if (needsA(f) && !acct) return false; if (/^co/.test(f.slots) !== !!S.co) return false; if (/^y/.test(f.slots) && !S.y) return false; if (/^ev$/.test(f.slots) && !S.ev) return false;
    if (!!S.r50 !== has('~r50')) return false; if (acct && !has('~acct')) return false; if (S.y && !has('~mat')) return false; if (S.ev && !has('~rel')) return false;
    if (/^rate\.fed/.test(f.id) && S.ev && S.ev !== 'fomc') return false; if (/^news\./.test(f.id) && f.slots === 'ev' && S.ev === 'fomc' && f.id !== 'news.move') return false;
    if (S.per) { if (!has('~per') && !/^(bot\.other|of\.|brain\.last|set\.night|bot\.weekstop|nq\.opens)/.test(f.id)) return /^(this week|this month|tonight)$/.test(S.per) && !/^(acct|accts)/.test(f.id) ? true : /^(tomorrow|(on )?monday)$/.test(S.per) && /^(keep|clock|day|bot\.back|pc\.back)/.test(f.id) || /^(in |by )?(january|jan)$/.test(S.per.replace(/^(this|for) /, '')) && /^(odds|plan)/.test(f.id); const p = S.per;
      if (f.id === 'bot.other') return /20(2[1-5]|1\d)$/.test(p); if (f.id === 'of.delta') return p === 'tomorrow'; if (/^of\.|^brain\.last|^set\.night/.test(f.id)) return /^(yesterday|last night)$/.test(p); if (f.id === 'bot.weekstop' || f.id === 'nq.opens') return /(monday|sunday)$/.test(p);
      if (/^week\./.test(f.id)) return /^(this|last) week$/.test(p); if (f.id === 'nq.prior') return /^(yesterday|last night)$/.test(p); if (f.id === 'nq.pwh') return p === 'last week'; if (f.id === 'rate.month') return /^(this|last) (week|month)$|^(in|for) (december|dec)$/.test(p); if (f.id === 'news.week') return /^(this|next) week$/.test(p); if (f.id === 'ag.sunday') return /(sunday|saturday)s?$/.test(p); return false; }
    return true;
  }
  function look(text, skip) {
    const S = slotsOf(text, true), q = X.words(S.rest.replace(/ ~per /g, ' ~per ')), kind = kindOf(text); if (!q.size) return null;
    const r = X.rank(q, kind, skip).filter((x) => slotOk(facts[x.i], S)); if (!r.length) return null; const o = r.find((x) => !X.fam(r[0].i, x.i));
    return { S, kind, q, r, top: facts[r[0].i], score: r[0].s, got: r[0].got, key: r[0].key, near: r[0].b, margin: r[0].s - (o ? o.s : 0), second: o ? facts[o.i].id : null };
  }
  /* the words are close, the thing is not: what the bots made or do right now, who is armed, today's Kalshi bets, the site factory have their own answers */
  const elsewhere = (w, f) => (/ can (i|we) trade (the |on |through )?news /.test(w) || / armed /.test(w) && !f.phr.some((p) => /\barmed\b/.test(p))) || (/^(nq|day)\./.test(f.id) && / did (we|i|us|you|the bots?|atlas|zlarior|lit) /.test(w))
    || (/^acct\./.test(f.id) && / (what|whats) (is |are )?(atlas|zlarior|lit|the bots?) (is )?doing /.test(w)) || (f.id === 'kalshi.now' && / (today|bankroll|stake|bet size) | (does|do) kalshi bet /.test(w)) || (/^ag\./.test(f.id) && / (factory|audits?|playbooks?|voicemail|expensive|pipeline|mrr) /.test(w));
  function match(text, skip) {
    const t = String(text || ''); if (t.length > 160 || BLOCK.test(plain(t))) return null; const m = look(t, skip); if (!m || m.score < LIMITS.min || m.margin < (m.near > 0.98 ? (m.q.size === 1 ? 0.6 : 1) : LIMITS.margin) || m.got < LIMITS.got || (m.q.size === 1 && !/~/.test([...m.q][0]) && m.near < 0.98)) return null;
    const tk = m.top.kind, w = plain(t); if (/^(date|time)$/.test(m.kind) && !/^(date|time)$/.test(tk) && m.near < 0.98) return null; if (/ when did /.test(w) && !/^(bot\.lasttrade|pc\.last|accts\.age|data\.fresh|rate\.fedrange)$/.test(m.top.id)) return null;
    if (elsewhere(w, m.top)) return null;
    if (m.q.size === 1 && /~/.test([...m.q][0]) && tk === 'date' && !/^(date|time)$/.test(m.kind) && w.trim().split(' ').length > 3) return null;
    return { id: m.top.id, score: m.score, margin: m.margin, slots: m.S, fact: m.top };
  }
  async function ask(text) {
    const m = match(text); if (!m || !m.fact.read) return null; let r = null; try { r = await m.fact.read(m.slots, text); } catch (_) { r = null; }
    if (!r || !r.text || r.nodata) return null; const x = C.reply('k_' + m.id, r); return fits(text, x) === true ? x : null;
  }
  return { match, ask, why: (t) => { const m = look(t); return m ? { id: m.top.id, score: +m.score.toFixed(3), margin: +m.margin.toFixed(3), second: m.second, words: [...m.q], kind: m.kind } : null; }, facts, look, X, slotOk };
}
/* more ways to say it, added to the phrasings above */
const MORE = `acct.balance: how much does ~acct have|whats in ~acct|~acct account|how we looking on ~acct|~acct current balance|check ~acct|money in ~acct|~acct account status|where are we at on ~acct|hows ~acct looking
acct.profit: how much have we made on ~acct|are we green on ~acct|~acct pnl since the start|~acct total gain|~acct overall profit or loss|is ~acct positive|how much is ~acct up or down
acct.pass: how much to pass ~acct|what is left on ~acct|~acct needs what to pass|how much more profit does ~acct need|dollars left to pass ~acct|money needed to pass ~acct|remaining on ~acct
acct.target: ~acct passing balance|number ~acct has to hit|target balance ~acct|where does ~acct have to get to pass|finish line for ~acct
acct.room: ~acct room left|how much can i lose on ~acct before it blows|how much before ~acct is gone|~acct loss room|how much is left to lose on ~acct|room remaining on ~acct|how close is ~acct to blowing|~acct buffer before it fails|how much more can ~acct lose
acct.floor: ~acct stop out level|the balance that fails ~acct|where is the floor on ~acct|what balance do i lose ~acct at|~acct blows at what balance|at what point is ~acct gone|minimum balance on ~acct|~acct limit line|how low can ~acct go
acct.dll: daily loss limit ~acct|how much can i lose a day on ~acct|~acct loss limit for the day|dll on ~acct|max daily loss ~acct|per day limit on ~acct|~acct daily drawdown|how much per day can ~acct lose
acct.maxsize: how many micros can i use on ~acct|~acct contract cap|max micros ~acct|max position on ~acct|how big can i go on ~acct|most contracts allowed on ~acct|how many contracts allowed on ~acct
acct.mll: ~acct max drawdown|how much drawdown does ~acct get|total loss limit on ~acct|~acct maximum loss|full drawdown amount on ~acct|mll on ~acct
accts.all: account balances|all my accounts|how my accounts doing|accounts status|run me through my accounts|where do all the accounts stand|whats every account at|list the accounts and balances|give me the numbers on every account
accts.count: how many accounts we got|how many accounts are there|how many evals do we have|how many funded accounts do i have|total number of accounts|what accounts do i have|list my accounts by type|how many accounts are live
accts.tight: which account should i worry about|which account is in trouble|which account is on the edge|which account is in the most danger|which account can lose the least|smallest cushion|lowest room account|who has the least room|which one is hanging on by a thread|most at risk account|account with the smallest drawdown left|which account blows first
accts.roomy: which account has the biggest cushion|account with the most room|who has the most room left|least risky account|which account is the safest|which one has the most slack|largest drawdown left
accts.lead: closest account to passing|which one is nearest to passing|which account passes next|who is closest to the target|which eval is nearest to done|first one to pass|which account has the least left to pass
accts.far: which account has the most left to pass|who needs the most profit|furthest behind eval|which eval has the most to go|slowest account to pass
accts.upmost: which account has the most profit|top account|which one made the most money|biggest gainer account|best account so far|which account is most profitable|highest profit account
accts.downmost: which account is losing money|which accounts are down|worst account so far|account with the biggest loss|any account in the red|lowest profit account|which one lost the most money|which account is underwater
accts.roomsum: total cushion|total room left|how much room do we have in total|total drawdown left on everything|room on every account combined|add up the room
accts.profitsum: total account profit|how much are we up in total|how much are the accounts up overall|total pnl on all accounts|profit on everything together|sum of all profits|whats my total profit
accts.age: when did the accounts last update|how old are the balances|is this balance fresh|time of the last balance|are the account numbers live|when was this updated
pay.when: when is the payout|when will ~acct pay|when does the money hit|how long until the first payout|expected payout date|when am i getting my money|when can i cash out|what day do i get paid|when is the first withdrawal|payout day
pay.need: how much more to get paid|how far is ~acct from a payout|what does ~acct need to pay out|how much more profit for a payout|left until payout|how much to go on ~acct for the payout|money needed before the payout
pay.first: amount of the first payout|how much will i get first|how much do they pay the first time|first payout how much|size of my first check|what do i get on the first payout
pay.max: max payout|biggest check i can get|most mffu will pay at once|highest payout on ~acct|how big can a payout be|largest payout per request|max withdrawal per payout|cap on withdrawals from ~acct
pay.min: smallest withdrawal|lowest payout|least they pay out|minimum withdrawal|whats the least i can take out|min amount for a payout
pay.buffer: buffer amount|what is the payout buffer|how much is the buffer|profit locked in the account|how much must stay in the account|money i cannot touch in ~acct|payout buffer for ~acct
pay.split: payout split|split with mffu|how much does mffu keep|what cut does mffu take|how much do i keep of a payout|percent of the payout i keep|80 20 split|my cut
pay.count: how many payouts do i get|number of payouts before live|how many sim payouts|max number of payouts|how many payouts until live|payouts until real money account
pay.often: how many days between payouts|how often do they pay|payouts how often|can i get paid every week|wait between payouts|how frequently can i withdraw|how long after a payout can i take another
pay.sofar: how much have i been paid|total paid out|have we been paid yet|payouts so far|any payouts yet|how much did i withdraw so far|money received from mffu|how much money have i actually made|has any money come in|did i get paid yet
pay.best: best day percent|is there a consistency rule|how much of the profit can be one day|50% day rule|one big day rule|max share of a single day|consistency percentage
pay.rules: rules for payouts|how does the payout work on ~acct|payout requirements|what are the rules to get paid|conditions to withdraw|explain the payout rules
pay.net: how much would i get from a 1000 payout|what is my part of 500|take home from a payout|after split what is 250
tax.rate: tax percentage|how much tax do i owe on a payout|save for taxes|set aside for taxes|how much goes to uncle sam|tax rate we use|what percent for taxes
clock.when: when do we have to trade by|when is the trade deadline|how long until we need a trade|when does the 7 days run out|how many days left to trade|date the accounts expire|deadline to place a trade|when does inactivity hit|when does mffu close ~acct for inactivity
clock.first: which account is due first|which account has the closest deadline|who needs a trade soonest|what account needs a trade monday|which one expires soonest|first deadline
clock.rule: seven day rule|7 day rule|how many idle days are allowed|mffu inactivity rule|max days without trading|what if we do not trade for a week|how often do i have to trade|can mffu close my account for not trading
keep.when: keep alive time|when is the next keep alive|what day is the keep alive|keep alive date|when do we do the keep alive|time for the keep alive trade|what time is the cutoff on monday|by what time does the pc have to be on
keep.size: how many micros on the keep alive|keep alive contract size|keep alive trade size|what is the keep alive|how much do we risk on the keep alive|explain the keep alive
odds.good: odds on ~acct|chances ~acct passes|probability ~acct passes|whats the chance of ~acct passing|percent chance ~acct passes|will we get a payout from ~acct|payout odds|chance of a payout by january|can ~acct pass
odds.lose: chance we lose ~acct|odds ~acct blows up|probability of blowing ~acct|how likely are we to lose ~acct|percent chance ~acct fails|odds ~acct dies|chance of losing the account|will we lose ~acct
odds.best: which account has the best odds|most likely to pass|which one is the best bet to pass|who has the highest chance of passing|best chance to pass
odds.worst: which one is a long shot|which account is a long shot|which eval probably fails|which account has the worst odds|least likely to pass|who has the lowest chance of passing|longest shot account|worst chance to pass
odds.sure: how accurate are the odds|are those odds reliable|how confident are you in the odds|where do the odds come from|should i trust the odds
odds.bad: worst case|what is the worst that could happen|if the market turns bad what happens|bad case numbers|what happens in a bad market
plan.month: how much a month|how much will ~acct make a month|income per month|money per month|monthly money from ~acct|what is the monthly estimate|how much per month should we expect|estimate for a month with ~acct
plan.now: the plan|what is the plan now|what are we doing next with the money|walk me through the plan|what is the january plan|plan going forward|current plan
plan.next: next key date|what dates matter|important dates|what is happening next|upcoming dates|next milestone
plan.decide: anything waiting on me|what do i need to decide|pending decisions|what needs my approval|do you need an answer from me|decisions for me
money.spent: how much have the accounts cost|what did all the accounts cost me|how much did all my evals cost|total spent|how much did the evals cost altogether|how much have i spent|how much money did i put in|what have i paid mffu|cost of all my evals so far|amount spent on accounts|how much have i sunk into this
money.net: am i up or down overall in real money|did we make our money back|real money profit|net after costs|payouts minus costs|am i in the hole|total in minus total out
price.eval: how much is a second ~acct|how much is it to get a ~acct|how much is a ~acct eval|~acct price|what does a ~acct cost|cost of a new ~acct|how much was ~acct|price of an eval|what do i pay for a ~acct|how much did i pay for ~acct|what did i pay for ~acct|how much for another ~acct
kalshi.now: how is kalshi doing|kalshi pnl|kalshi numbers|kalshi record|how much is kalshi up|kalshi bot results|are the kalshi bets winning|kalshi wins and losses
picks: stock picks|any picks|picks from the spider|what stocks does the spider like|did the spider pick anything
bot.on: is the bot on|is ~acct on|are we live|is trading on|are bots running|is ~acct active|is trading paused|bot status|are the bots off
bot.why: why are we not trading|why is ~acct off|why are we paused|how come the bots are off|what is the reason trading is off|why did we stop trading|why is the bot not trading
bot.back: when do we start trading|when does the bot turn back on|when will ~acct be back|when are we trading again|when does the pause end|until when is trading off|how long are the bots off|when does ~acct start again
bot.how: ~acct strategy|what is the ~acct strategy|how does the ~acct bot trade|whats ~acct do|what setups does ~acct take|~acct rules|~acct explained|tell me how ~acct trades|when does ~acct buy
bot.diff: what are the bots|list the bots|which strategies do we run|how many bots do we have|~acct or ~acct whats different|compare the two strategies|difference between the bots
bot.stop: where is the stop|stop size|how wide is the stop|how many points is the stop|~acct stop loss|what stop does ~acct use|minimum stop size
bot.target: what target does ~acct use|~acct take profit|where does ~acct take profit|how is the target set|what is the profit target on a trade|how big are the targets
bot.size: ~acct risk per trade|how much do we risk per trade|dollars risked per trade|how much money is on each trade|how does ~acct size|how much is one trade risking
bot.manage: does the stop move|when do we go breakeven|how are trades managed|breakeven move|stop to breakeven|trailing stop rule
bot.weekstop: what is the monday rule|when does ~acct stop for the week|what happens after a loss|does ~acct stop after losing|rule after losing trades
bot.hours: ~acct trading hours|when can ~acct enter|what time does ~acct stop entering|hours ~acct is active|what session does ~acct trade|when is ~acct trading during the day|entry window
bot.flat: how late can a trade go|do the bots hold overnight|are trades held overnight|when are we flat by|time bots go flat|what time are trades closed|flat time|when do positions get closed|closing time for trades|when does everything have to be closed
bot.news: does ~acct trade news|do we stop for news|do bots trade through ~rel|news rule|are the bots off during ~rel|does ~acct pause for ~rel
bot.lasttrade: last trade|most recent ~acct trade|when did we last trade|what was our last trade|when was the last ~acct trade|last fill|how did the last ~acct trade do
bot.losing: why is ~acct losing|why are we losing|why do we keep losing|what went wrong with ~acct|why did ~acct lose money
bot.paper: is it real money|are we on sim|are these real accounts|real or paper|is this paper trading|live money or sim
bot.other: does ~acct work in other years|~acct in 2021 to 2025|how does ~acct do in old data|past years for ~acct
week.pnl: how much are we down ~per|how much did we make ~per|pnl for ~per|results ~per|how did we do ~per|profit ~per|what did we lose ~per|are we green ~per|~per results|how much money ~per
week.count: trades ~per|total trades ~per|how many losses ~per|how many did we win ~per|win rate ~per|how many times did we trade ~per|wins and losses ~per
week.worst: worst loss ~per|biggest losing trade ~per|what was the worst trade ~per|which trade lost the most ~per
week.best: what was the best trade ~per|biggest winning trade ~per|best win ~per|which trade made the most ~per
week.reject: how many setups did we skip ~per|setups rejected ~per|why were setups turned down ~per|missed setups ~per|setups we passed on ~per
res.versions: how many versions were tested|how many variants did we test|total versions of strategies|number of variations tested
res.count: how many strategies have been tested|strategies tested|how many public strategies did we try|how many strategies passed|did any strategy survive|how many ideas have we tested|strategies that survived
res.miss: which public strategy came closest|best strategy in the foundry|nearest miss in the foundry|closest one to passing the tests
res.reject: what got rejected|rejected ideas|what have we rejected|last rejected idea|which tests failed|what failed recently
res.hour: best time to trade|best time for ~acct|which time of day is best|best hours to trade|what hour makes the most money
of.control: who is in control buyers or sellers|did buyers or sellers win|buyers in control|sellers in control|who had control|was it buyers or sellers|buying or selling pressure
of.value: whats the poc|poc level|value area high|value area low|vah and val|where is value|poc and value area
of.absorb: absorption levels|did anyone absorb|was there absorption|show me the absorption|absorption at the highs
of.poor: poor high or poor low|is there a poor high|was the low a poor low|any poor highs|unfinished high
of.delta: does delta mean anything tomorrow|delta edge for the next day|does the next day follow delta|is delta predictive
of.cvd: cvd at the close|cvd divergence|how was cvd|whats cvd doing|cvd last hour
of.poctouch: does the poc get revisited|how often does price hit the poc|poc magnet|chance we go back to the poc
vix: vix|vix today|what is the vix at|vix number|how high is the vix|fear level
vxn: what is the vxn|vxn today|nasdaq vix|vxn number
vol.day: how many points should i expect|what range should i expect|how much will nq move|range for today|how many points today|expected range today|how big will the day be|predicted nq range|todays range forecast|how far can nq go today|forecast range for the next session
vol.avg: usual size of a day|normal size of a day for nq|average nq range|normal range for nq|how many points does nq move on average|nq average range|whats a normal day in points|average points per day|usual daily range|how big is an average day
vol.atr: atr|what is the atr|nq atr|current atr
vol.term: how is volatility|is volatility high or low|market calm|is it calm|vix term structure|is the vix curve normal|volatility outlook
gamma.now: gamma|gamma reading|positive or negative gamma|whats gex|gamma today|is gamma negative|dealers gamma position
gamma.streak: days of positive gamma|positive gamma how many days|how long has it been positive gamma|gamma positive in a row
gamma.range: gamma range|how much does nq move after this gamma|range gamma points to
dix: whats the dix|dark pools|dark pool number|dix reading|dark pool level
liq.stops: where are the stops|where is the liquidity|stops above and below|where are stops resting|biggest liquidity pools|where do stops sit|liquidity levels
liq.above: strongest level above us|what is right above price|closest level above|level above us|resistance above|where is resistance|first resistance|nearest resistance|next level up
liq.below: whats underneath price|what is right below price|closest level below|level below us|support below|where is support|first support|nearest support|next level down
liq.draw: where are dealers pulling price|what level is most likely|draw|where is price drawn to|most likely level to get hit|which way do dealers lean
day.onh: overnight high|odds of the overnight high|does the overnight high get taken|overnight high break chance
day.onl: overnight low|odds of the overnight low|does the overnight low get taken|overnight low break chance
day.gap: gap fill|odds of a gap fill|does the gap fill|gap fill chance|will we fill the gap|how often does the gap get filled
day.regime: is it a trend day|chop or trend|what regime are we in|trending or ranging|regime|is it a chop day|rotation or trend
day.dir: which way is the market going|is nq going up|direction|up or down|bullish or bearish tomorrow|what way will nq go|will nq go up or down|market direction
day.twins: twin days|similar days|what happened on similar days|look alike days|days that look like this one|what did twins do
brain.score: brain accuracy|how often is the brain right|brain score|how many calls has the brain gotten right|is the brain any good|forecast hit rate|how accurate are the forecasts
brain.last: how did the brain do last session|brain last call|did the last forecast hit|last forecast result|was the brain right yesterday
spiders: what have the spiders found|spiders|what is the spider seeing|any news from the spiders|latest spider catch
nq.last: nq price|price of nq right now|where is nq trading|whats nq at|nq last|nasdaq price|how is nq|current nq price
nq.prior: what did nq do ~per|where did nq finish ~per|high ~per|low ~per|what was the high ~per|what was the low ~per|nq range ~per|close ~per|prior day high and low|yesterdays high and low
nq.pwh: weekly high and low|high ~per|low ~per|prior week low|nq high ~per|nq low ~per
nq.overnight: overnight range|what happened overnight|how did nq do overnight|overnight session|nq overnight
nq.open: is the market open now|market open|are markets open|is nq trading right now|are we open|is the market closed
nq.opens: when do markets open|next open|what time does the market open|when does nq open|when does globex open|when is the next session
nq.es: nq against es|who led nq or es|is nq stronger than es|es vs nq|nq or es stronger
data.fresh: is the data fresh|is the data up to date|when was data last updated|data status|how fresh is the data|any holes in the data
rate.y: what does a ~mat pay|~mat paying|~mat rate|what is the ~mat at|~mat today|yield on the ~mat|whats the ~mat yielding|how high is the ~mat
rate.fedrange: ~rel rate|rates|interest rates|the ~rel|what is the ~rel rate now|~rel rate right now|current ~rel range|did they raise rates|last rate change|what did the ~rel do|last time the ~rel moved rates|rates right now|when did the ~rel last move
rate.fednext: when is the ~rel|when is the ~rel meeting|next ~rel meeting|when does the ~rel decide|next ~rel rate decision|when is the next rate decision|when is the ~rel announcement
rate.curve: curve|is the curve inverted right now|whats the yield curve doing|yield curve shape|is it still inverted|inverted yield curve
rate.s210: 2s10s spread|two ten spread|difference between the ~mat and ~mat|~mat minus ~mat|2 10 spread
rate.month: are rates higher than ~per|are yields higher than ~per|are yields up ~per|how have yields moved ~per|did rates go up ~per|yields ~per|10 year change ~per|are yields going up or down
earn.next: next big earnings|when are the next earnings|what earnings are coming|who has earnings next|next company to report|big tech earnings dates
earn.when: ~co earnings|when are ~co earnings|when does ~co have earnings|what day does ~co report|~co report date|~co next report
earn.last: last ~co earnings|how did nq do after ~co|how did nq react to ~co|nq reaction to ~co last time|after ~co reported what did nq do
earn.usual: how much does nq move after ~co|~co effect on nq|does ~co move nq|average nq move on ~co|nq move on ~co report|how many points does ~co move nq
earn.weight1: ~co weight|how big is ~co in the index|~co percent of nq|weight of ~co in the nasdaq|how much of the nasdaq is ~co
earn.weight: big tech weight|how much of the nasdaq is big tech|weight of big tech|share of the big 8 in nq|how concentrated is nq
earn.all: average move on earnings|nq move on earnings days|how big are earnings moves|earnings day range
earn.most: which earnings move nq the most|biggest mover for nq on earnings|which report matters most for nq|what company swings nq most
news.when: ~rel when|when is the next ~rel|~rel this month|what time does ~rel come out|when do we get ~rel|next ~rel date|what day does ~rel come out|~rel time
news.last: ~rel|whats ~rel at|last ~rel|what is ~rel now|what was the last ~rel|how did ~rel come in|latest ~rel number|~rel reading|where is ~rel at
news.unemp: unemployment|what is unemployment|current unemployment|whats the unemployment rate|how many people are unemployed
news.move: how bad is ~rel for nq|is ~rel a big mover|how much does nq move after ~rel|nq on ~rel days|how big is the move on ~rel|nq move on ~rel|how many points does nq move on ~rel|~rel move in points|first five minutes after ~rel
news.next: next news|next big news|what is the next news event|next big release|when is the next big news|whats the next event|next data release
news.today: news today|is there any news today|whats on the calendar today|economic news today|big news today|any red folder today
news.week: what news is ~per|big news ~per|any news ~per|what is on the calendar ~per|economic events ~per
ag.leads: leads|total number of leads|how many leads|how many businesses do we have|how many leads are there|lead count
ag.hot: hot leads|hot leads count|how many are hot|how many strong leads|how many leads are hot
ag.called: how many calls did we make|have we called any leads|how many businesses have we called|calls made|how many leads were contacted|any calls made yet
ag.first: first lead to call|who is the best lead|who do i call|give me a lead to call|who do i ring first|hottest lead
ag.price: how much is a website|how much do we charge|what do we sell a site for|website prices|price of a site|how much are our websites|how much for a site|what are our prices for sites|agency prices
ag.starter: cheapest thing we sell|lowest price package|starter price|how much is the starter site|cost of the starter|starter site cost|price of the starter package|cheapest site|our cheapest package
ag.engine: call engine cost|price of the call engine|how much for the call engine|call engine
ag.3d: 3d site price|price of the 3d site|how much for the 3d site|cost of a 3d website|signature site price|most expensive package
ag.monthly: what does each client owe a month|how much do clients owe every month|monthly price for a site|how much a month does a client pay|monthly fee|how much per month for a website|monthly fees|what is the monthly fee on a site|recurring fee
ag.deposit: how much upfront|deposit for a site|deposit|upfront cost of a site|how much is due upfront|what do they pay to start|how much to start a site
ag.noup: nothing upfront|no upfront option|can they pay nothing upfront|no deposit option|what if they have no money upfront|pay monthly with no deposit
ag.time: how long to build a site|how many days to build a website|when is a site ready|how long does a site take|how long until the site is done|time to build a site
ag.care: care plan|what is in the care plan|whats included every month|what does the care plan cover|what do they get for the monthly fee
ag.gbp: google profile price|google profile cleanup|how much for the google profile|cost to fix a google listing|google business profile price
ag.comm: commission|how much do callers make|caller pay per sale|what does a caller earn|how much do we pay callers|what is the commission
ag.hours: can i ring leads in the evening|can i call at 8pm|how early can i call people|is it too late to call leads|when can i call leads|calling hours|what time can i call|when am i allowed to call|legal calling hours|hours i can call leads|when should calls stop
ag.sunday: can we call ~per|calls on ~per|is calling on ~per allowed|can i call leads ~per|am i allowed to call on ~per
ag.script: what do i open the call with|how should i open a sales call|first thing to say on a cold call|call script|what do i say to a lead|what do i say when they answer|cold call opener|script for calls|what should i say on the phone|sales script
ag.sold: have we sold any sites|how many websites did we sell|any clients yet|how many sales so far|agency sales|did we sell a site yet|how much has the agency made
ag.demos: demo sites|do we have demos|sample websites|show me our demos|examples of our sites
pc.on: is the computer on|pc on or off|is the pc running|is the pc up|pc|is my pc off|computer status
pc.last: last pc report|when did the pc last check in|how long since the pc reported|when was the last pc update|last contact with the pc
pc.back: when does the pc turn back on|when is the pc on again|when will the computer be back|pc back on date|when should the pc be on again
pc.nt: is ninjatrader on|ninjatrader status|ninjatrader open|is ninja running|is ninjatrader connected
set.alerts: my phone does not buzz|i dont get any alerts|alerts not working on my phone|how do i turn on alerts|phone alerts|turn on alerts|how do i get notifications|why am i not getting alerts|notifications on my phone
set.dark: make the screen dark|make the screen black|turn the lights off on the site|dark mode|light mode|change to light mode|how do i turn on dark mode|switch the theme|change the look to dark
set.widget: widget|how do i add the widget|phone widget|put my accounts on the home screen|install the widget|lock screen widget
set.voice: change the voice|different voice|how do i change your voice|can you sound different|voice settings|use another voice
set.night: night shift|what did the night shift find|what happened last night while i slept|night shift report|what got done overnight`;
/* never his to answer here: an order, advice, or something of his own (planner, mail, bills, notes) */
const BLOCK = / (should(?! (i|we) (expect|worry))|buy \d|sell|go long|go short|arm|unpause|unarm|remind|add|delete|move the|mark|cancel|write|translate|explain what|teach|recommend|advice|joke|poem|email|emails|calendar(?! today| this| next)|meeting(?!s? date)s?|dentist|doctor|birthday|birthdays|bills?|rent|landlord|passport|shift|shifts|groq|api key|password|phrase|hidden|guarantee|guaranteed|open the|open my|take me|go to|what version|compare|week look|get me|put me|in a (long|short)|(long|short) (nq|now|here|it)|close (my|the|all|every|it|this|that)|account number|account id|login|due tomorrow|due today|my list|to do list|todo) | (put|place|set|move|widen|tighten) (a|the|my) (stop|order|limit|target|trade) | (turn|flip|switch|start|stop) (the |my )?(trading|bots?|lit|zlarior|atlas|strategy) /;
export default createKnow;
