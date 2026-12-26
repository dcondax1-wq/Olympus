/* JARVIS THINKS (wave 12-26, lane j-agent): a big question answered without a key. It breaks the question into steps, reads several pages of Olympus,
 * puts them side by side and says what it would pick and why, with the $ or the deadline in the reason. Plain rules over the site's own files: it never
 * guesses a number, never writes, never sends, and never tells him to arm, trade or size (trading words also pass safe() in reach.js rep()).
 *
 *   const T = createThinker(C)                  C = the readers of reach.js (get, world, read, search, pages, planner, rep, link, ...)
 *   T.match(text) -> 't_next' | 't_accts' | 't_research' | 't_goal' | 't_choose' | 't_worth' | 't_risks' | 't_client' | 't_path' | 't_week' | 't_multi' | 't_why' | 't_then' | null   instant, no data
 *   await T.ask(text) -> reply + { result }     the usual pack reply: text, from, links, visual, follow, steps (what it read, in order)
 *   T.pack() -> { id: 'think', defs, pick, run }      the same jobs as tools for the AI brain (agent.js loadPacks adds it when a key is on)
 * Every step is told while it runs: window 'jarvis:step' { text, page } (docs/JARVIS_FULL.md) and again in reply.steps.
 * PRIVATE: a line of his Planner in the answer makes the whole answer private (it stays on the phone); the AI's tool gets the same answer without it.
 * Pure ES2020, no lookbehind, no DOM. Test: tests/test_w26_j-agent.mjs */

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const obj = (x) => (isObj(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const dot = (s) => { const t = String(s || '').trim(); return t && !/[.!?]$/.test(t) ? t + '.' : t; };
const low1 = (s) => (/^[A-Z][a-z]/.test(s) && !/^(ATLAS|LIT|MFFU|NQ|Mon|Tue|Wed|Thu|Fri|Sat|Sun|Zlarior|Rapid)\b/.test(s) ? s[0].toLowerCase() + s.slice(1) : s);
const sum = (l) => l.reduce((a, b) => a + b, 0);
const list = (l) => (l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} and ${l[l.length - 1]}`);

/* ------------------------------------------------------------------------------------------------ which kind of thinking a question asks for (n = reach.js N(text)) */
const LEAD = '^ (?:(?:please|pls|hey|ok|okay|so|jarvis|and|now|can you|could you|would you|will you|i want you to|i need you to|go|just) )*';
const DO = '(?:do|work on|focus on|be doing|tackle|start with|start on|get done|handle|finish|prioriti[sz]e|spend (?:my )?time on|be working on)';
const LATER = / next (?:week|month|year|time|monday|tuesday|wednesday|thursday|friday|saturday|sunday|session|quarter|summer|semester) /;
const MINUTES = / (?:i|ive|we) (?:have|got|only have|have got|just have)(?: about| around| only| like)? (\d{1,3}|an?|half an|one|two|three) (?:free |spare )?(minutes?|mins?|hours?|hrs?|h)(?: free| to spare)? /;
const RESEARCH_RX = new RegExp(LEAD + '(?:do )?(?:some |a |deep |your |full |quick |proper |real )*(?:research|look (?:deep )?into|dig (?:deep )?into|deep ?dive (?:on|into)|investigate|study|figure out|find out|get to the bottom of|analy[sz]e)(?: on| into| about| of)? (.{3,}) $');
const ACCT = '(?:mffu |prop |trading |five |5 |funded )*accounts?';
const R = {
  why: /^ (?:but |and |ok |so )*(?:why|why (?:is )?(?:that|this)(?: one)?|why not (?:the )?(?:others?|something else)|how do you know(?: that)?|how come|how (?:did|do) you (?:get|know|decide|work)(?: that| there| it)?(?: out)?|show (?:me )?(?:your|the) (?:work|steps|sources|thinking)|what did you (?:read|check|look at|weigh|compare)|are you sure|explain (?:that|your (?:answer|pick|reasoning))|walk me through (?:it|that)) $/,
  then: /^ (?:and |ok |so |then )*(?:what else|whats next after (?:that|this)|(?:what (?:is |comes )?)?after (?:that|this)|then what|what then|(?:what is |whats )?(?:the )?(?:second|next) (?:best|one|thing)|something else|anything else|done|i did (?:it|that)|done (?:with )?that,? what now|cant do that(?: now| right now)?|not now what else) $/,
  accts: new RegExp(` (?:rank|weigh up|size up|judge) (?:all )?(?:of )?(?:my |the |our )${ACCT} | which (?:one )?(?:of my |of the )?accounts? (?:should (?:i|we) (?:focus|care|worry|put|protect|keep)|matters?|is (?:the )?(?:best|worst|most important|strongest|weakest|most valuable|worth (?:the )?(?:most|keeping))|(?:do|would) (?:i|you) (?:focus|keep|protect)|deserves) | whats? (?:is )?my (?:best|worst|most important|strongest|weakest|most valuable) account `),
  choose: / (?:trading|trade|the bots?|bots|nq|futures) (?:or|vs|versus|over|and) (?:on |to |do )?(?:the |my |an )?(?:agency|websites?|website business|web business|clients|selling websites) | (?:agency|websites?|website business|web business|clients|selling websites) (?:or|vs|versus|over|and) (?:on |to )?(?:the |my )?(?:trading|bots?|nq|futures) /,
  worth: / (?:is|are) (?:all )?(?:this |the |my |prop |nq |futures )?(?:trading|this|bots?|mffu|prop firms?|evals?)(?: thing| stuff| business)? (?:even |really |actually |still )?(?:worth (?:it|my time|the time|the money)|working|paying off|profitable|going anywhere) | am i (?:even |really |actually )?(?:on track|making (?:any |real |any real )?(?:money|progress)|getting anywhere|wasting (?:my )?(?:time|money)|doing (?:ok|okay|well|good)) (?:$|with|at|on|in|overall)| should i (?:quit|give up(?: on)?|stop|drop) (?:trading|the bots?|mffu|prop) /,
  risks: / (?:biggest|main|top|real|worst|greatest) (?:risks?|threats?|dangers?|weak ?(?:points?|spots?)) (?:$|for me|to me|right now|now|i have|i face|we have|we face|in all|overall|today|this)| what (?:could|can|might|would) (?:still )?go wrong | what should (?:i|we) (?:be )?(?:most |really )?worr(?:y|ied)(?: about)? (?:$|most|now|right now|first)/,
  client: / (?:get|land|win|sign|find|close|sell) (?:me |us )?(?:my |a |the |our |an )?(?:very )?(?:first |1st |next |new |more |another |paying )*(?:website |agency |web |site )?(?:clients?|customers?|sale) /,
  week: / (?:why|how come) (?:did|have|are|was|were|is) (?:we|i|it|the bots?|the accounts?|this week|last week|the week|atlas) .*(?:los\w+|down|red|bad|negative|losing).* ?(?:this|last|the|that) week | (?:what went wrong|what happened) (?:this|last) week | why (?:was|is) (?:this|last) week (?:so )?(?:bad|down|red|negative) /,
  path: / (?:what (?:has|have|needs?) to happen|what (?:would|will|does|do) it take|what do (?:i|we) need|whats? (?:is )?(?:the )?(?:road|path|way|plan|steps?)|(?:the |my )?(?:road|path|steps)) (?:for|to|before|until|till) .*(?:payout|paid|pass|passes|funded|pays) /,
};
const HOWTO = / (?:how|plan|steps|help me|walk me|what (?:would|will|does|do) it take|way to|road to|path to|strategy) /;
const MORE = / (?:how (?:can|do|could|would|should|might) (?:i|we)|what (?:would|will|does) it take (?:for me )?to|(?:whats|what is) the (?:fastest|quickest|best|easiest|safest|realistic) (?:way|path|road) (?:for me )?to|is there a way to|(?:make|give) me a plan to|plan to|help me) (?:actually |realistically |ever )?(?:make|earn|get to|get|reach|hit|bring in|clear) (?:me )?(?:to )?/;
const PER = ' (?:a|per|each|every|this|next) (?:month|mo) | monthly ';
/** "$5,000" "5k" "ten thousand" near "a month" -> 5000 | null */
export function monthGoal(text) {
  const t = String(text || '').toLowerCase().replace(/,(?=\d{3})/g, ''), m = /\$? ?(\d+(?:\.\d+)?) ?(k|grand|thousand)?\b(?! ?(?:in|of|%|x\b))/.exec(t); if (!m) return null;
  const v = +m[1] * (m[2] ? 1000 : 1); return v >= 100 && v <= 200000 ? v : null;
}
const PARTS = (body) => body.replace(/ (?:and )?(?:then )?(?:tell|let|give|show) me .*$/, ' ').replace(/ (?:and )?(?:what|which|how) (?:matters|should|to) .*$/, ' ').split(/ ?, ?(?:and )?| and | plus | then /).map((x) => x.trim().replace(/^(?:my|the|our|any) /, '')).filter((x) => x.length > 2);
const MULTI = new RegExp(LEAD + '(?:check|look at|go (?:through|over)|review|read|run through|look over) (.+) $');
export function thinkMatch(n, raw, last) {
  if (n.trim().length < 3) return null;
  if (last && R.why.test(n)) return 't_why'; if (last && R.then.test(n) && last.kind === 't_next') return 't_then';
  if (/ (?:page|pages|dashboard|screen|tab|hub|remind|task|note|email|text|calendar event) /.test(n)) return null;
  if (R.accts.test(n) && !/ (?:closest|likely|room|floor|balance|made|lost|money|week|month) /.test(n)) return 't_accts';
  if (/ (?:should|focus|better|worth|time|pick|choose|which|prioriti[sz]e|or|vs|versus|compare) /.test(n) && R.choose.test(n) && !/ (?:how (?:is|are)|status|news) /.test(n)) return 't_choose';
  const x = RESEARCH_RX.exec(n); if (x && !/^(?:page|hub|galaxy|lab)s? /.test(x[1] + ' ') && !/^(?:it|that|this|them|how to|the best way to|when|where|who|my (?:bills?|notes?|shifts?|personal))\b/.test(x[1]) && !(/ (?:figure|find) out /.test(n) && !/^(?:why|about)\b/.test(x[1]))) return 't_research';
  if (/ (?:deep ?dive|research (?:this|it) for me|everything (?:you|we) know about) /.test(n) && topicOf(n).length > 2) return 't_research';
  if (R.worth.test(n)) return 't_worth';
  if (R.risks.test(n) && !/ (?:lit|zlarior|per trade|a trade|kalshi|gamma) /.test(n)) return 't_risks';
  if (new RegExp(PER).test(n) && MORE.test(n) && (monthGoal(raw) || / (?:more money|money|more) /.test(n)) || /^ (?:so |ok |jarvis |please )*(?:how (?:can|do|could) (?:i|we)|help me) (?:to )?make (?:some |a lot |way )?more money $/.test(n)) return 't_goal';
  if (R.week.test(n)) return 't_week';
  if (R.client.test(n) && HOWTO.test(n) && !/ (?:pitch|script|price|cost) /.test(n)) return 't_client';
  if (R.path.test(n) && !/ (?:odds|chance|when|how much|how far) /.test(n)) return 't_path';
  const m = MULTI.exec(n); if (m && PARTS(String(raw || '').toLowerCase().replace(new RegExp('^.*?\\b(?:check|look at|go (?:through|over)|review|read|run through|look over) '), '').replace(/[?.!]+$/, ' ')).length > 2) return 't_multi';
  if (LATER.test(n) && !/ and why /.test(n)) return null;
  const about = / (?:about|with|to make|to get|to pass|to fix|if) /.test(n.replace(/ (?:about|with) (?:the |my )?(?:agency|websites?|trading|bots?|day|time|life|money) /, ' '));
  if (MINUTES.test(n) && / (?:what|whats|do|use|best|should|can) /.test(n) && !about) return 't_next';
  if (new RegExp(` what (?:should|do|can|must) (?:i|we) ${DO}(?: on)?(?: next| first| now)? (?:for|in|with) (?:the |my )?(?:agency|website business|websites|trading) (?:next |now |today )?$`).test(n)) return 't_next';
  if (about) return null;
  if (new RegExp(` what (?:should|do|can|must|would) (?:i|we|you) (?:actually |really )?${DO}(?: on)? (?:right )?(?:now )?(?:next|first)`).test(n)) return 't_next';
  if (new RegExp(` what (?:should|do|must) (?:i|we) ${DO} (?:.* )?(?:and|but) (?:why|tell me why|the reason) `).test(n)) return 't_next';
  if (/ what should (?:i|we) (?:focus on|prioriti[sz]e|work on|be (?:doing|working on|focus(?:ed|ing) on))(?: today| tonight| now| right now| this week| this weekend| most)? $/.test(n)) return 't_next';
  if (/ (?:best|smartest|right|next|highest (?:value|leverage)|most (?:important|valuable|useful)) (?:next )?(?:move|step|thing (?:to do|for me to do|i (?:can|should|could) do)|use of my time|task)(?: for me| for us)?(?: (?:right )?now| today| tonight| this week| to do)?(?: and why)? $/.test(n) && / (?:what|whats|which|pick|give|tell|my|the) /.test(n)) return 't_next';
  if (/ (?:what matters (?:the )?most|what is (?:the )?most important|(?:my )?(?:top|number one|1|biggest|first) priority|where (?:should|do) i (?:start|begin))(?: right now| now| today| tonight| this week| for me)?(?: and why)? $/.test(n)) return 't_next';
  return null;
}
/** the thing to research, without the words around it */
export function topicOf(n) {
  const x = RESEARCH_RX.exec(n); let t = x ? x[1] : (/ (?:deep ?dive|everything (?:you|we) know about)(?: on| into)? (.+) $/.exec(n) || [])[1] || '';
  t = (' ' + t + ' ').replace(/ (?:for me|please|and (?:tell|show|give|explain|let) .*|in detail|deeply|properly|right now|and why|what we know about|whats up with|what is up with|what happened (?:to|with)|on olympus|across the (?:site|pages)) /g, ' ');
  return t.replace(/^ (?:(?:the|my|our|a|an|about|on|into|whether|if) )+/, ' ').replace(/ (?:trading )?(?:strateg(?:y|ies)|ideas?|setups?|trading|as an? (?:edge|idea|strategy)|for (?:nq|trading)) $/, ' ').trim();
}

/* ------------------------------------------------------------------------------------------------ the thinker */
export function createThinker(C) {
  const { get, world, usd, n0, plural, first, oddsOf, dn, day, from, rep, link, read, words1 } = C;
  let last = null;                                                 // what it answered last (for "why?" and "what else?"), this visit only
  const fire = (d) => { try { if (typeof C.onStep === 'function') C.onStep(d); if (typeof window !== 'undefined' && typeof window.dispatchEvent === 'function' && typeof CustomEvent === 'function') window.dispatchEvent(new CustomEvent('jarvis:step', { detail: d })); } catch (_) { /* no page */ } };
  /* one line of work: the steps he sees, and the sources they came from */
  const work = () => { const steps = [], src = []; return { steps, src,
    step(t, page) { if (steps.indexOf(t) < 0) { steps.push(t); fire({ text: t, page: page || '' }); } },
    cite(s) { const k = words1(s, 90), of = k.split(' · ')[0]; if (k && !src.some((x) => x.split(' · ')[0] === of)) src.push(k); } }; };
  const near = (xs) => xs.slice(0, 3).map(([href, label]) => link(href, label));
  const P = { mffu: ['renaissance/mffu.html', 'Open MFFU center'], agency: ['agency/', 'Open Agency HQ'], drafts: ['renaissance/agency.html', 'Open Agency'], call: ['agency/call.html', 'Open Call script'], plan: ['business/plan.html', 'Open Money plan'], planner: ['renaissance/planner.html#daily', 'Open Planner'], galaxy: ['renaissance/hubs/brain.html', 'Open Research galaxy'], autopsy: ['research/litautopsy/', 'Open LIT autopsy'], journal: ['journal/', 'Open Trade journal'] };
  const end = (kind, w, lines, x) => { const t = lines.filter(Boolean), r0 = rep(kind, t.join('\n'), { from: w.src.slice(0, 5).join(' | ').slice(0, 160).replace(/ \| [^|]*$/, (m, i, a) => (a.length < 160 ? m : '')), steps: w.steps.slice(0, 12) }), r = { ...r0, say: rep(kind, t.slice(0, 2).join(' ')).say, ...x };      /* out loud: the answer and its reason, the rest is on the screen */ last = { kind, at: C.now(), r, x: x || {} }; delete r.why; delete r.rest; return r; };
  const hour = () => { const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(C.now())).forEach((v) => { p[v.type] = v.value; }); return { h: +p.hour, wd: p.weekday }; };
  const EST = 'an estimate, not a promise';

  /* ---- the facts more than one kind of question needs */
  const AO = { atlas: 'ATLAS funded', zlarior: 'Zlarior B50', rapid1: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2', fresh25: 'Zlarior 25K #2' };
  async function money(w) {                                        // what trading is worth a month, by kind of market (ATLAS alone, after costs)
    const j = await get('business/atlas_only.json'), r = obj(obj(j).rows); if (!r.H2 || num(r.H2.usd_month) == null) return null;
    w.step('Read the money plan: 2,000 test runs in three kinds of market'.replace('2,000', n0(j.n)), 'plan'); w.cite(from('Money plan', j.made).from);
    return { fair: r.H2, good: obj(r.H1), bad: obj(r.REF), tax: num(j.tax) || 0, n: j.n, of: (k, key) => obj(obj(obj(r[k]).accounts)[AO[key]]) };
  }
  async function agency(w) {
    const [b, s] = await Promise.all([get('renaissance/agency_bot.json'), get('agency/leads/summary.json')]); if (!b && !s) return null;
    w.step('Read the agency: leads, drafts, prices', 'agency'); if (b) w.cite(from('Agency', b.made).from); else w.cite(from('The lead list', s.t).from);
    const p = obj(obj(b).pipeline), of = (id) => arr(obj(b).offers).find((x) => x.id === id) || null, st = arr(p.stages).find((x) => x.id === 'drafted'), sm = obj(s);
    const fd = arr(obj(b).first_dollar);
    return { leads: num(sm.n), hot: num(+(/the (\d+) hot/.exec(String(sm.next)) || [])[1]), called: num(obj(sm.pipe).called), waiting: num(p.waiting) || 0, year: num(p.forecast_first_year), odds: num(obj(st).odds), clients: num(obj(obj(b).money).clients), collected: num(obj(obj(b).money).collected), goal: num(obj(b).goal_month), starter: of('starter'), engine: of('callengine'), noup: of('no_upfront'), first: fd, deposit: num(+(/\$([\d,]+) deposit/.exec(String(obj(fd.find((x) => x.id === 'deposit')).text)) || ['', ''])[1].replace(/,/g, '')) || null };
  }
  /* business hours for a call: weekdays 10 AM to 6 PM is legal everywhere (agency/callrules.json rules5) */
  const canCall = () => { const { h, wd } = hour(); return !/Sat|Sun/.test(wd) && h >= 10 && h < 18 && !/-(12-25|01-01|07-04)$/.test(day()); };
  async function clock(W) {                                         // the 7-day rule: which accounts, when, what is at stake in $
    const c = W.clock.find((x) => x.date && x.date >= W.today); if (!c) return null;
    const e = W.week.find((x) => x.date === c.date && !x.auto), cut = e && (/\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(String(e.what)) || [])[1], pr = obj(obj(await get('business/plan.json')).prices), fund = W.rows.find((r) => r.funded && c.names.some((x) => /atlas/i.test(x)));
    const fee = sum(c.names.filter((x) => !/atlas/i.test(x)).map((x) => (/50K/i.test(x) ? pr.builder50k : /rapid/i.test(x) ? pr.rapid_eod25k : pr.builder25k) || 0));
    const at = [fund && fund.bal > 0 ? `ATLAS's ${usd(fund.bal, true)} of profit` : '', fee ? `about ${usd(fee)} to buy the ${c.names.filter((x) => !/atlas/i.test(x)).length === 1 ? 'eval' : 'evals'} again` : ''].filter(Boolean);
    const days = Math.round((Date.parse(c.date) - Date.parse(W.today)) / 864e5);
    return { c, cut: cut || '', by: `${dn(c.date)}${cut ? `, before ${cut}` : ''}`, days, stake: at.join(' and '), usd: (fund ? Math.max(0, fund.bal) : 0) + fee };
  }
  /* what the live rules really did with real fills: signals, not fills (one signal can fill on several accounts) */
  async function record(bot, w) {
    const j = await get('trading/trades.json'); if (!j) return null; const t = arr(j.trades).filter((x) => x.src === 'live' && x.bot === bot && num(x.usd) != null); if (!t.length) return null;
    w.step(`Read the trade journal: ${plural(t.length, 'real ' + bot + ' fill')}`, 'journal'); const lastDay = t.map((x) => x.day).sort().pop(); w.cite(from('Trade journal', lastDay).from);
    const sig = {}; t.forEach((x) => { const k = x.day + x.hm; (sig[k] = sig[k] || { usd: 0, day: x.day }).usd += x.usd; }); const s = Object.values(sig), win = t.filter((x) => x.usd > 5), los = t.filter((x) => x.usd < -5), best = s.slice().sort((a, b) => b.usd - a.usd)[0], tot = sum(t.map((x) => x.usd));
    return { fills: t.length, signals: s.length, wonSig: s.filter((x) => x.usd > 5).length, usd: tot, won: win.length, lost: los.length, best, rest: tot - best.usd, last: lastDay, since: t.map((x) => x.day).sort()[0] };
  }

  /* ================================================================ 1. what should I do next, and why */
  async function weigh(o) {
    const w = work(), W = await world(), out = []; w.step('Checked your deadlines', 'plan'); if (W.goals.updated) w.cite(from('Goals page', W.goals.updated).from);
    const k = await clock(W);
    if (k) out.push({ id: 'keep', area: 'trading', name: 'the keep-alive deadline', do: 'Have the PC and the bot on for the keep-alive trades', by: k.by, days: k.days, now: k.days <= 0, min: 5, usd: k.usd, score: k.days <= 0 ? 100 : 0,
      why: `That is the last day before MFFU can close ${list(k.c.names)} (7 days without a trade).${k.stake ? ` At stake: ${k.stake}.` : ''}`, tail: 'Ask Claude for the next click.' });
    w.step('Checked the decisions that wait on you', 'plan');
    arr(W.dec).filter((x) => isObj(x) && x.status === 'open').forEach((x) => { const d = obj((/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}/.exec(String(x.by)) || [])), left = d[0] ? Math.round((Date.parse(`${d[0]}, ${W.today.slice(0, 4)} 12:00 UTC`) - Date.parse(W.today + 'T12:00Z')) / 864e5) : null, days = left != null && left < -200 ? left + 365 : left, q = String(x.question).replace(/\s*\([^)]*\)/g, ''), at = W.rows.find((r) => r.key === 'atlas'), od = /atlas/i.test(q) && x.tell ? oddsOf(W.goals, 'atlas') : null;
      if (days != null && days < 0) return;
      out.push({ id: 'decide', area: 'trading', name: `the decision "${words1(q, 60)}"`, do: `Decide: ${dot(q)}`.replace(/\?\.$/, '?').replace(/\.$/, ''), by: String(x.by || ''), days, now: true, min: 5, usd: 0, score: days != null && days <= 2 ? 75 : x.tell ? 30 : 12,
        why: od && at ? `It is your call, so only the numbers: ATLAS is ${usd(at.go)} from its first payout. If it trades again, ${od.good} in 100 to get there by ${od.by} in a market like 2026, ${od.bad} in 100 in one like 2021-25.${x.why ? ' ' + dot(x.why) : ''}` : dot(x.why || x.recommend_why || 'It waits on your yes or no') }); });
    const dj = await get('business/decisions.json');
    arr(obj(dj).todo).filter((x) => isObj(x) && !x.ask && x.what && !x.until).forEach((x) => out.push({ id: 'pc:' + x.id, area: 'trading', name: low1(String(x.what)), do: String(x.what), by: String(x.by || ''), days: null, now: false, atPc: true, min: 5, usd: 0, score: 10, why: dot(x.why) }));
    const a = await agency(w);
    if (a) {
      const calls = canCall(), v = a.starter ? `${usd(a.starter.setup)} + ${usd(a.starter.monthly)} a month` : '', none = a.called === 0 ? 'none of them called yet' : `${n0(a.called)} called so far`;
      const ev = a.waiting && a.year ? Math.round(a.year / a.waiting) : null, base = `One yes is ${v}${a.deposit ? `, with a ${usd(a.deposit)} deposit first` : ''}. ${a.leads ? `${n0(a.leads)} leads${a.hot ? `, ${a.hot} hot` : ''}, ${none}.` : ''} It is the only money here that does not wait for ${W.paused ? W.pause.label : 'the market'}.`;
      if (calls && a.hot) out.push({ id: 'call', area: 'agency', name: 'calling website leads', do: 'Call the first 10 hot website leads', by: 'today, 10 AM to 6 PM', days: null, now: true, min: 30, usd: ev ? ev * 10 : 0, score: 52, why: base, go: P.call });
      if (a.waiting) out.push({ id: 'drafts', area: 'agency', name: 'the website drafts', do: `Approve or skip the ${a.waiting} website drafts`, by: '', days: null, now: true, min: a.waiting, usd: a.year || 0, score: calls ? 40 : 50, why: `${base}${calls ? '' : ' Shops are closed for calls now, so clear the desk work.'}${a.year ? ` All ${a.waiting} together: about ${usd(a.year)} in the first year at today's odds, ${EST}.` : ''}`, go: P.drafts });
      if (!calls && a.hot) out.push({ id: 'call', area: 'agency', name: 'calling website leads', do: 'Call the first 10 hot website leads', by: 'the next weekday, 10 AM to 6 PM', days: null, now: false, min: 30, usd: ev ? ev * 10 : 0, score: 45, why: base, go: P.call });
    }
    if (!o.noPlan) { const pl = await C.planner().catch(() => null), t = pl && pl.has ? arr(pl.tasks).filter((x) => x && !x.done && x.due && x.due <= W.today) : [];
      if (pl && pl.has) w.step('Checked your Planner', 'today');
      t.slice(0, 3).forEach((x, i) => { const late = x.due < W.today; out.push({ id: 'task', area: 'planner', name: `"${words1(x.text, 60)}"`, do: words1(x.text, 100), by: late ? `it was due ${dn(x.due)}` : 'today', days: 0, now: true, min: 15, usd: 0, score: 60 - i - (late ? 1 : 0), why: late ? `It is on your Planner and ${dn(x.due)} has passed, so do it or move it.` : 'You put it on your Planner for today, and nothing with a harder deadline comes before it today.', go: P.planner, mine: true }); }); }
    return { w, W, out, k };
  }
  const minutesOf = (n) => { const m = MINUTES.exec(n); if (!m) return null; const v = { a: 1, an: 1, one: 1, two: 2, three: 3, 'half an': 0.5 }[m[1]] || +m[1]; return Math.round(v * (/^h/.test(m[2]) ? 60 : 1)); };
  const areaOf = (n) => (/ (?:agency|websites?|clients?|leads) /.test(n) ? 'agency' : / (?:trading|bots?|atlas|mffu|accounts?|lit) /.test(n) ? 'trading' : null);
  async function next(n, o) {
    const x = o || {}, { w, W, out, k } = await weigh(x), mins = x.minutes || minutesOf(n || ''), area = x.area || areaOf(n || ''), skip = x.skip || [];
    if (!out.length) return null;
    const can = out.filter((c) => c.now && (!area || c.area === area) && !skip.includes(c.do)).map((c) => ({ ...c, part: mins && c.min > mins && (c.id === 'drafts' || c.id === 'call') ? mins : 0 })).filter((c) => !mins || c.min <= mins || c.part).sort((a, b) => b.score - a.score || b.usd - a.usd), top = can[0];
    w.step(`Weighed ${out.length} things by deadline, then by $`, '');
    const wait = out.filter((c) => !c.now && (!area || c.area === area) && !skip.includes(c.do)).sort((a, b) => (a.days == null ? 99 : a.days) - (b.days == null ? 99 : b.days)), must = k && k.days > 0 && top && top.id !== 'keep' && (!area || area === 'trading') && !skip.includes(out[0].do) ? out.find((c) => c.id === 'keep') : null;
    if (!top) { const c = wait[0]; if (!c) return end('t_next', w, [`Nothing${area ? ` in ${area === 'agency' ? 'the agency' : 'trading'}` : ''} needs you right now.`, skip.length ? 'That was the last thing on my list. Rest, or ask me to research something.' : ''], { result: { next: null } });
      return end('t_next', w, [`Nothing to do ${mins ? `in ${mins} minutes` : 'right now'}${area ? ` for ${area === 'agency' ? 'the agency' : 'trading'}` : ''}.`, `The next one: ${low1(c.do)}${c.by ? `, by ${c.by}` : ''}.`, `Why: ${c.why}`, c.tail || ''], { links: near([c.go || P.plan, P.mffu]), result: { next: null, later: c.do, by: c.by, why: c.why }, follow: ['What could go wrong?', 'How do I get my first client?'], why: out, rest: skip }); }
    const doText = top.part ? (top.id === 'drafts' ? `Approve or skip ${top.part} of the website drafts` : `Call ${Math.max(1, Math.floor(top.part / 3))} hot website leads`) : top.do, then = can.filter((c) => c.id !== top.id && c !== top)[0] || (must ? null : wait[0]);
    const lines = [`Do this next: ${low1(doText).replace(/^./, (c) => (top.mine ? doText[0] : c))}${mins ? ` (about ${Math.min(mins, top.min)} minutes)` : ''}${top.by && !/^today$/.test(top.by) && !top.mine ? `, by ${top.by}`.replace('by today, ', 'today, ') : ''}${/[?]$/.test(doText) ? '' : '.'}`.replace(/\?, by/, '? By').replace(/([^.?])$/, '$1.'), `Why: ${top.why}`, top.tail || '',
      must ? `Do not miss: ${must.by}. ${dot(must.do)} ${must.why} ${must.tail}` : '', then ? `After that: ${low1(then.do)}${then.by && !/^today$/.test(then.by) ? ` (${then.by})` : ''}.`.replace('?.', '?') : ''];
    const priv = [top, then].some((c) => c && c.mine) && !C.planOpen(); if (priv) w.cite('Your Planner (this phone)');
    return end('t_next', w, lines, { private: priv, links: near([top.go, must || top.id === 'keep' ? P.mffu : null, then && then.go, P.plan].filter(Boolean)), visual: { kind: 'steps', title: 'What to do next', unit: '', data: { items: [top, must, then].filter(Boolean).slice(0, 4).map((c) => ({ t: words1(`${c === top ? doText : c.do}${c.by ? ` (${c.by})` : ''}`, 90), done: false })) }, from: w.src[0] || 'Goals page' },
      follow: ['Why that one?', 'What else?', 'What could go wrong?'], why: out, rest: skip.concat(top.do), top, area, mins,
      result: { do: doText, why: top.why, by: top.by, do_not_miss: must ? { what: must.do, by: must.by, why: must.why } : undefined, after_that: then && !then.mine ? then.do : undefined, weighed: out.filter((c) => !c.mine).map((c) => ({ what: c.do, by: c.by, can_do_now: c.now, estimate_usd: c.usd || undefined })) } });
  }
  function why() {                                                 // "why?" after an answer of his: what it read, what it weighed, what it left out
    const l = last; if (!l) return null; const w = work(); l.r.steps.forEach((s) => w.steps.push(s)); w.src.push(...String(l.r.from || '').split(' | ').filter(Boolean));
    const c = arr(l.x.why), top = l.x.top;
    if (l.kind === 't_next' && c.length) {
      const others = c.filter((x) => !top || x.do !== top.do).sort((a, b) => b.score - a.score).slice(0, 4).map((x) => `${x.do.replace(/[?.]$/, '')}: ${x.now ? (x.usd ? `can start now, about ${usd(x.usd)} at today's odds, but ${top && top.score > x.score ? 'less pressing' : 'no deadline today'}` : 'can wait, it has ' + (x.by ? `until ${x.by.replace(/^until /, '')}` : 'no deadline')) : x.atPc ? 'needs you at the PC' : `not possible yet (${x.by})`}.`);
      const r = { ...rep('t_why', [top ? `Because ${low1(top.why)}` : 'Nothing could be done right now.', 'The rule I use: a hard deadline today first, then your own plan for today, then the most $ I can point at.', others.length ? `What I left for later:\n${others.join('\n')}` : ''].filter(Boolean).join('\n'), { from: l.r.from, private: l.r.private || c.some((x) => x.mine && others.join().includes(x.do)) && !C.planOpen(), links: l.r.links, steps: w.steps }), follow: ['What else?', 'What could go wrong?'] };
      return r;
    }
    const e = arr(l.x.evidence);
    return { ...rep('t_why', [`I read ${plural(l.r.steps.length, 'thing')} for that:`, ...l.r.steps.map((s, i) => `${i + 1}. ${s}.`), e.length ? `What decided it: ${e.join(' ')}` : '', 'Every number is from those files. Where I say estimate, it is a test run, not a promise.'].filter(Boolean).join('\n'), { from: l.r.from, links: l.r.links, steps: l.r.steps, private: l.r.private }), follow: arr(l.r.follow).slice(0, 3) };
  }

  /* ================================================================ 2. the accounts side by side, with a verdict */
  async function accounts(kind) {
    const w = work(), W = await world(), rs = W.rows.filter((r) => r.go != null); if (rs.length < 2) return null;
    w.step(`Read ${plural(rs.length, 'account')}: balance, room, what is left`, 'mffu'); w.cite(C.acctSrc(W).from);
    const m = await money(w), k = await clock(W); if (k) w.step('Checked the 7-day clocks', 'accounts');
    const row = (r) => { const f = m ? m.of('H2', r.key) : {}, b = m ? m.of('REF', r.key) : {}, od = oddsOf(W.goals, r.key); return { r, pay: num(f.pay_6m), payBad: num(b.pay_6m), lost: num(f.lost_6m), usd6: num(f.usd_6m), bad6: num(b.usd_6m), od, need: r.go / Math.max(1, r.room || 1), clock: (W.clock.find((c) => c.names.some((x) => x === r.name || (r.key === 'atlas' && /^ATLAS/.test(x)))) || {}).date || null }; };
    const L = rs.map(row), fund = L.find((x) => x.r.funded), tight = L.slice().filter((x) => x.r.room != null).sort((a, b) => a.r.room / a.r.max - b.r.room / b.r.max)[0], worst = L.slice().filter((x) => x.lost != null).sort((a, b) => b.lost - a.lost)[0] || tight, best6 = L.slice().filter((x) => x.usd6 != null).sort((a, b) => b.usd6 - a.usd6)[0];
    w.step('Compared them: nearest to real money, most likely to be lost, first deadline', '');
    const main = fund || L.slice().sort((a, b) => a.need - b.need)[0], c = (x) => `${Math.round(x)} in 100`;
    const lines = [fund ? `${main.r.name} matters most: it is the only one that can pay real money now, ${usd(main.r.go)} from its first payout.` : `${main.r.name} matters most: it needs the least for the room it has (${usd(main.r.go)} to pass, ${usd(main.r.room)} room).`,
      main.pay != null ? `Paid within 6 months in the test: ${c(main.pay)} in a market like late 2026, ${c(main.payBad)} in one like 2021-25.` : '',
      worst && worst !== main ? `Weakest: ${worst.r.name}, ${usd(worst.r.room)} room for ${usd(worst.r.go)} to go${worst.lost != null ? `; the test loses it ${c(worst.lost)} times` : ''}. Expect the least from it.` : '',
      best6 && best6 !== main && best6.usd6 > 0 ? `Could pay the most later: ${best6.r.name}, about ${usd(best6.usd6)} in 6 months in a fair market and ${usd(best6.bad6)} in a bad one, but it has to pass first.` : '',
      k ? `First deadline: a trade by ${k.by} on ${list(k.c.names)}, or MFFU can close ${k.c.names.length === 1 ? 'it' : 'them'}.` : '', '',
      ...L.map((x) => `${x.r.name}: ${usd(x.r.bal, x.r.funded)}, ${usd(x.r.go)} ${x.r.funded ? 'to the first payout' : 'to pass'}, ${usd(x.r.room)} room`), W.paused ? `Trading is paused until ${W.pause.label}, so only the clocks move now.` : ''].filter((s, i, a) => s || (i && a[i - 1]));
    return end(kind || 't_accts', w, lines, { links: near([P.mffu, P.plan]), evidence: [main.pay != null ? `payout chance in 6 months ${c(main.pay)} for ${main.r.name}.` : '', worst && worst.lost != null ? `Lost in 6 months ${c(worst.lost)} for ${worst.r.name}.` : ''].filter(Boolean),
      visual: { kind: 'compare', title: m ? 'Paid within 6 months, fair market' : 'Room left', unit: m ? '%' : '$', data: { items: L.map((x) => (m ? { name: x.r.name, value: Math.round(x.pay || 0), max: 100 } : { name: x.r.name, value: Math.round(x.r.room || 0), max: x.r.max })) }, from: w.src[m ? 1 : 0] || w.src[0] }, follow: ['Why that one?', 'What has to happen for the first payout?', 'What should I do next and why?'],
      result: { matters_most: main.r.name, weakest: worst && worst.r.name, accounts: L.map((x) => ({ account: x.r.name, stage: x.r.funded ? 'funded' : 'eval', balance_usd: Math.round(x.r.bal), to_go_usd: Math.round(x.r.go), room_usd: Math.round(x.r.room || 0), paid_6m_pct_fair: x.pay, paid_6m_pct_bad: x.payBad, lost_6m_pct_fair: x.lost, last_day_to_trade: x.clock })) } });
  }

  /* ================================================================ 3. research: several pages, the tests, side by side */
  const stem = (x) => x.replace(/(ing|ed|es|s)$/, '').replace(/(.)\1$/, '$1');
  const ALIAS = { 'opening range breakout': 'orb', 'opening range': 'orb', orb: 'opening range', 'break even': 'breakeven', 'order blocks': 'order block', 'fair value gaps': 'fvg', 'fair value gap': 'fvg' };
  const VERDICT = { kept: 'kept', live: 'kept', rejected: 'rejected', testing: 'testing', lead: 'tested', decide: 'tested', note: 'tested' };
  /* every write-up that carries all the words of the topic: { counts, top } */
  async function tests(topic, w) {
    const [h, f, lb] = await Promise.all([get('research/hub.json'), get('nq/hubs/research.json'), get('research/foundry/leaderboard.json')]), ts = C.terms(topic).map(stem).filter((x) => !/^(why|work|good|bad|los|lose|losing|win|happen|idea|test|edge)$/.test(x)); if (!ts.length || (!h && !f && !lb)) return null;
    const hits = new Map(), add = (title, text, st, d) => { const T0 = new Set(C.terms(title).map(stem)), B = new Set(C.terms(`${title} ${text}`).map(stem)); if (!ts.every((x) => B.has(x)) || C.hidden.test(title + text)) return; if (ts.length > 1 && ts.filter((x) => T0.has(x)).length < ts.length / 2 && !C.N(`${title} ${text}`).trim().split(' ').map(stem).join(' ').includes(ts.join(' '))) return; const k = title.toLowerCase().replace(/[^a-z]/g, '').slice(0, 22); if (hits.has(k)) return; hits.set(k, { title: words1(title, 100), text: words1(text, 280), st: VERDICT[st] || 'tested', d: String(d || ''), s: ts.filter((x) => T0.has(x)).length }); };
    arr(obj(h).items).forEach((x) => add(String(x.title || ''), String(x.summary || ''), x.status, x.date)); arr(obj(f).findings).forEach((x) => add(String(x.t || first(x.s)), String(x.s || ''), x.v, x.d));
    arr(obj(lb).misses).concat(arr(obj(lb).survivors)).forEach((x) => { if (!x || !x.name) return; const net = num(x.net_2125), bad = arr(x.failed).length; add(String(x.name).replace(/\s*\[.*?\]/g, ''), `${net == null ? '' : `Over 2021-25 the test ${net < 0 ? 'lost' : 'made'} ${usd(Math.abs(net))}`}${bad ? `, ${net > 0 ? 'but' : 'and'} it failed ${plural(bad, 'check')}` : ''}.`.replace(/^, (?:and|but) it/, 'It'), bad ? 'rejected' : 'kept', obj(lb).generated && String(lb.generated).slice(0, 10)); });
    const l = [...hits.values()].sort((a, b) => b.s - a.s || b.d.localeCompare(a.d)), n = (st) => l.filter((x) => x.st === st).length; if (!l.length) return null;
    w.step(`Checked the verdict of ${plural(l.length, 'test')} on file`, 'galaxy'); w.cite(from('The research lists', obj(f).asof || obj(h).built).from);
    return { all: l, kept: n('kept'), rejected: n('rejected'), testing: n('testing'), other: n('tested') };
  }
  const tidy = (x) => { const a = x.replace(/\s+-\s.*$/, '').replace(/[.…]+$/, '').trim(); return a.length > 12 ? a : x.replace(/[.…]+$/, '').trim(); };
  /* the sentence of a write-up that says how it came out, on his topic: never the order that started it, never a line cut in the middle */
  const gist = (x, ts) => { const ss = C.sentences(x.text.replace(/\b(NQ|ES|MNQ)1!(\s+[A-Z])?/g, (m, a, b) => a + (b ? '.' + b : '')).replace(/\s*\([^)]*(?:_|\+)[^)]*\)/g, '')), sc = (s, i) => { const b = new Set(C.terms(s).map(stem)); return ts.filter((t) => b.has(stem(t))).length + (/\b(no|none|not|lost|lose|beat|fail\w*|pass\w*|kept|worse|better|holds?|held)\b|[$%]/i.test(s) ? 1.5 : 0) - (/\bowner|dossier|asked\b/i.test(s) ? 3 : 0) - (/…$/.test(s) ? 1.2 : 0) - i * 0.05; }; const l = ss.map((s, i) => [sc(s, i), s]).sort((a, b) => b[0] - a[0])[0]; return l && l[0] > 0.2 && l[1].length > 20 ? words1(l[1].replace(/…$/, ' ...'), 230) : ''; };
  async function litLosing() {
    const w = work(), a = await read('autopsy'), r = await record('LIT', w), at = await record('ATLAS', w), v = await get('nq/hubs/vol.json'), T = await tests('LIT', w), wk = await get('trading/trades.json');
    if (!a || a.nodata) return null; w.step('Read the LIT autopsy, trade by trade', 'autopsy'); w.cite(a.from); void wk;
    const fi = arr(a.facts.findings), g = (rx) => fi.map(String).find((x) => rx.test(x)) || '', st = /streak is (\d+) LIT setups ([A-Z][a-z]{2} \d+ - [A-Z][a-z]{2} \d+): (\d+) real winners \((\d+) losses/.exec(g(/^The streak is/)), vx = /VIX was (\d+)\+ on (\d+) of (\d+) setups \(2026 normal (\d+)%/.exec(g(/VIX was/)), tr = /(\d+) of (\d+) days were one-way trend days \(normal (\d+)%\)/.exec(g(/trend days/)), wit = /(\d+) of (\d+) were WITH the 4H trend/.exec(g(/WITH the 4H/));
    const now = num(arr(obj(obj(v).latest).vix)[1]); if (now != null) { w.step('Checked how wild the market is now (VIX)', 'vol'); w.cite(from('Volatility weather (CBOE)', v.asof).from); }
    w.step('Compared the real losses with a normal year and with ATLAS', '');
    const lines = ['Short answer: the market changed on LIT, not one broken rule. It needs calm, two-sided days and got fast, one-way ones.',
      r ? `Real money: ${plural(r.signals, 'LIT trade')} since ${dn(r.since)}, ${r.wonSig} won, ${usd(r.usd, true)}.${at ? ` ATLAS over about the same weeks: ${at.signals} trades, ${at.wonSig} won, ${usd(at.usd, true)}.` : ''}` : '',
      st ? `The whole streak (${st[2]}, tested on the same rules): ${st[1]} setups, ${st[3]} real winners.` : '',
      vx && tr ? `What was different: VIX at ${vx[1]} or more on ${vx[2]} of ${vx[3]} setups (normal ${vx[4]}%), and ${tr[1]} of ${tr[2]} were one-way days (normal ${tr[3]}%).` : '',
      wit ? `What was not the cause: it did not fight the trend. ${wit[1]} of ${wit[2]} setups were with it.` : '',
      T && T.rejected ? `Fixes: ${T.rejected} rejected tests on file touch LIT, wider stops and trend filters among them. No easy fix is left.` : '',
      now != null && vx ? `Now: VIX is ${n0(now, 1)}, ${now < +vx[1] ? `under that ${vx[1]} line, so one of the two bad conditions is gone. That proves nothing by itself` : `still over that ${vx[1]} line`}.` : '',
      `How sure: fairly on the cause, not on the future. ${r ? `${r.signals} real trades are few, and the` : 'The'} 1-minute test over 2021-25 is still missing. LIT stays paused; nothing to change today.`];
    return end('t_research', w, lines, { links: near([P.autopsy, P.journal, P.galaxy]), evidence: [vx ? `VIX ${vx[1]}+ on ${vx[2]} of ${vx[3]} setups against ${vx[4]}% normally.` : '', T ? `${T.rejected} rejected fixes on file.` : ''].filter(Boolean),
      visual: at && r ? { kind: 'bars', title: 'Real trades, $', unit: '$', data: { items: [['LIT', Math.round(r.usd)], ['ATLAS', Math.round(at.usd)]] }, from: 'Trade journal' } : null, follow: ['Research ATLAS', 'Show me your work', 'Is trading worth it?'], result: { short: lines[0], points: lines.slice(1).filter(Boolean) } });
  }
  async function botResearch(bot) {
    const w = work(), W = await world(), r = await record(bot, w), m = await money(w), T = await tests(bot, w); if (!r) return null; const key = bot === 'ATLAS' ? 'atlas' : 'zlarior', row = W.rows.find((x) => x.key === key), od = oddsOf(W.goals, key);
    const wks = arr(obj(await get('nq/week_review.json')).weeks).filter((x) => obj(x.totals).n); if (wks.length) w.step(`Compared the last ${wks.length} weeks`, 'week');
    const luck = r.usd > 0 && r.best.usd > r.usd * 0.5, share = Math.round(100 * r.best.usd / r.usd), red = wks.filter((x) => x.totals.usd < 0).length;
    const lines = [`Short answer: ${bot} is ${usd(r.usd, true)} on real trades${luck ? `, but one trade made ${share > 100 ? 'more than all of it' : `${share}% of it`}. Promising, not proven.` : r.usd > 0 ? ', spread over several winners.' : '. It has not earned its place yet.'}`,
      `The record: ${plural(r.signals, 'trade')} since ${dn(r.since)}, ${r.wonSig} won. Best one ${usd(r.best.usd, true)} on ${dn(r.best.day)}; all the others together ${usd(r.rest, true)}.`,
      wks.length > 1 ? `Lately: ${red} of the last ${wks.length} weeks were down across the accounts, ${usd(sum(wks.map((x) => x.totals.usd)), true)} in all.` : '',
      m && bot === 'ATLAS' ? `The test, ATLAS alone on all accounts: about ${usd(m.fair.usd_month)} a month in a market like late 2026, ${usd(m.good.usd_month)} in a good one, ${usd(m.bad.usd_month)} in one like 2021-25, ${EST}.` : '',
      row && bot === 'ATLAS' ? `Its own account: ${usd(row.bal, row.funded)}, ${usd(row.go)} from the first payout${od ? `, ${od.good} in 100 by ${od.by} in a good market and ${od.bad} in a bad one if it trades again` : ''}.` : '',
      T ? `Ideas to improve it: ${T.all.length} on file, ${T.rejected} rejected, ${T.kept} kept${T.testing ? `, ${T.testing} still testing` : ''}.` : '',
      `Do the sources agree? ${m && bot === 'ATLAS' ? `Yes on the main point: it earns in a market like 2026 and almost nothing in one like 2021-25 (${usd(m.bad.usd_month)} a month). The market decides, not the settings.` : 'The real trades are too few to judge the test by.'}`,
      'What would settle it: the first payout, and 30 more trades that are not one big winner.'];
    return end('t_research', w, lines, { links: near([P.journal, P.plan, P.galaxy]), evidence: [`one trade is ${share}% of the real profit.`], visual: wks.length > 1 ? { kind: 'bars', title: 'All accounts by week, $', unit: '$', data: { items: wks.slice().reverse().map((x) => [String(x.label).split(' - ')[0], Math.round(x.totals.usd)]) }, from: 'Week in review' } : null, follow: ['Research why LIT is losing', 'Show me your work', 'Is trading worth it?'], result: { short: lines[0], points: lines.slice(1).filter(Boolean) } });
  }
  async function research(n) {
    const topic = topicOf(n); if (topic.length < 3) return null; const t = ` ${topic} `;
    if (/ (?:lit|zlarior) /.test(t) && !/ (?:50k|25k|account) /.test(t) && (/ (?:los\w+|bad|struggl\w+|down|broke|broken|wrong|fail\w*|stopped) /.test(t) || topic.split(' ').length <= 2)) return litLosing();
    if (/ atlas /.test(t) && !/ (?:account|funded|payout|odds|vs|and|or) /.test(t) && topic.split(' ').length <= 6 && / (?:win\w*|works?|working|los\w+|making|earning|good|bad|down|up|doing|slow\w*) /.test(t)) return botResearch('ATLAS');
    if (/^(?:the )?(?:atlas|atlas bot|atlas strategy|how atlas (?:works|is doing)|atlas (?:edge|performance|results))$/.test(topic)) return botResearch('ATLAS');
    if (/^(?:accounts|mffu accounts|prop accounts)$/.test(topic)) return accounts('t_research');
    if (/^(?:agency|website business|websites|web design business)$/.test(topic)) return client('t_research');
    const w = work(), ts = C.terms(topic), pages = C.rankPages(topic).filter((x) => x.score >= 3 * Math.min(2, ts.length) && !x.page.private && !x.page.heavy && !['planner', 'jarvis'].includes(x.page.area)).slice(0, 3), got = [];
    for (const { page: p } of pages) { const r = await read(p.id, topic); if (!r || r.private || r.nodata || !r.text) continue; w.step(`Read ${p.name}`, p.id); w.cite(r.from); const ls = C.sentences(r.text.replace(/\n/g, ' ')), sc = (s) => { const b = new Set(C.terms(s)); return ts.filter((x) => b.has(x)).length; }, best = ls.map((s, i) => [sc(s) - i * 0.01, s]).sort((a, b) => b[0] - a[0])[0]; got.push({ p, r, lead: ls.slice(0, 2).join(' '), hit: best && best[0] >= 1 && ls.indexOf(best[1]) > 1 ? best[1] : '' }); }
    const T = await tests(topic, w) || (ALIAS[topic] ? await tests(ALIAS[topic], w) : null); if (!got.length && !T) return null; if (!T && got.length < 2) return null;
    const name = words1(topic, 50), judged = T ? T.kept + T.rejected : 0, rej = T ? T.all.filter((x) => x.st === 'rejected') : [], kept = T ? T.all.filter((x) => x.st === 'kept') : [], open1 = T ? T.all.filter((x) => x.st === 'testing') : [], other = T ? T.all.filter((x) => x.st === 'tested') : [];
    w.step(got.length > 1 || T ? 'Put them side by side' : 'Checked it against the tests', '');
    const verdict = !T ? `nobody has tested "${name}" here, so this is what the pages show, not proof.` : !judged ? `"${name}" is on file ${plural(T.all.length, 'time')}, but no test has a final yes or no yet.` : !T.kept ? `as a trading idea "${name}" did not hold up: ${judged === 1 ? 'the one judged test was rejected' : `all ${judged} judged tests were rejected`}.` : !T.rejected ? `"${name}" held up: ${judged === 1 ? 'the one judged test was kept' : `all ${judged} judged tests were kept`}.` : `mixed. ${T.kept} of ${judged} judged tests on "${name}" were kept, ${T.rejected} rejected${T.kept > T.rejected ? '' : ', so most ways to use it fail'}.`;
    const pt = (x, word) => { const f = gist(x, ts); return `${word}: ${tidy(x.title)}${x.d ? ` (${dn(x.d)})` : ''}${f && !f.startsWith(tidy(x.title).slice(0, 20)) ? `. ${dot(f)}` : '.'}`; };
    const lines = [`Short answer: ${verdict}`, ...got.map((g) => `${g.p.name}: ${g.lead}${g.hit ? ' ' + g.hit : ''}`), kept[0] ? pt(kept[0], 'Held up') : '', rej[0] ? pt(rej[0], 'Did not') : '', open1[0] ? pt(open1[0], 'Still testing') : '', !judged && other[0] ? pt(other[0], 'On file') : '',
      T && got.length ? (T.kept ? 'So: useful to know the day by, but only the kept tests count as evidence for a rule.' : judged ? 'So: read it to know what kind of day it is, not as a reason to trade.' : '') : '', `I read ${list([got.length ? plural(got.length, 'page') : '', T ? plural(T.all.length, 'test result') : ''].filter(Boolean))}.`];
    return end('t_research', w, lines, { links: near(got.map((g) => [g.p.href, 'Open ' + g.p.name]).concat(T ? [P.galaxy] : [])), visual: judged > 1 ? { kind: 'split', title: 'Tests on file', unit: '', data: { parts: [['Kept', T.kept], ['Rejected', T.rejected], ['Open', T.testing + T.other]].filter((x) => x[1]) }, from: 'The research lists' } : (got[0] && got[0].r.visual) || null, evidence: judged ? [`${T.kept} kept against ${T.rejected} rejected.`] : [],
      follow: ['Show me your work', got[0] ? `What does the ${got[0].p.name} page say?` : 'What did we test for ATLAS?'], result: { topic: name, short: lines[0], pages: got.map((g) => ({ page: g.p.name, says: g.lead, source: g.r.from })), tests: T ? { kept: T.kept, rejected: T.rejected, testing: T.testing, examples: [...kept.slice(0, 2), ...rej.slice(0, 3)].map((x) => ({ title: x.title, verdict: x.st, says: first(x.text, 1) })) } : null } });
  }

  /* ================================================================ 4. a money goal, broken into what it takes */
  const roads = async (w) => { const W = await world(), m = await money(w), a = await agency(w); return { W, m, a }; };
  const perClient = (a) => (a && a.odds ? Math.ceil(1 / a.odds) : null);
  async function goal(text) {
    const w = work(), { W, m, a } = await roads(w); if (!m && !a) return null; const G = monthGoal(text) || (a && a.goal) || 5000, own = !!monthGoal(text), c = perClient(a);
    const lines = [], s = a && a.starter, sites = s ? Math.ceil(G / s.setup) : 0, calls = c && sites ? sites * c : 0, noup = a && a.noup ? Math.ceil(G / a.noup.monthly) : 0, eng = a && a.engine ? Math.ceil(G / a.engine.monthly) : 0;
    w.step(`Worked out what ${usd(G)} a month takes on each road`, '');
    if (a && s) { lines.push(`Short answer: the agency is the road you control. ${usd(G)} a month = ${plural(sites, 'Starter site')} a month at ${usd(s.setup)}.`);
      if (calls) lines.push(`What that takes: about ${n0(calls)} calls a month, ${Math.ceil(calls / 21)} each weekday, near ${Math.ceil(calls / 21) * 3} minutes a day. That uses 1 yes in ${c} calls, a guess until your own calls replace it.`);
      if (noup && eng) lines.push(`Or as steady income: ${eng} Call engine clients at ${usd(a.engine.monthly)} a month, or ${noup} "nothing upfront" sites at ${usd(a.noup.monthly)}.`);
      lines.push(`Where you are: ${a.leads ? `${n0(a.leads)} leads, ${a.called ? `${n0(a.called)} called` : 'none called'}` : 'no lead list'}, ${plural(a.clients || 0, 'client')}, ${usd(a.collected || 0)} collected.`); }
    if (m) lines.push(`Trading: about ${usd(m.fair.net_month)} a month after tax in a market like late 2026, ${usd(m.good.net_month)} in a good one, ${usd(m.bad.net_month)} in one like 2021-25 (${EST}).${W.paused ? ` Paused until ${W.pause.label}.` : ''} In a fair market that is ${Math.round(100 * m.fair.net_month / G)}% of ${usd(G)}, so treat it as a bonus. The agency numbers are before tax.`);
    if (a) lines.push(`First step: ${canCall() ? 'call the first 10 hot leads, about 30 minutes' : a.waiting ? `clear the ${a.waiting} drafts now and call 10 hot leads the next weekday` : 'call the first 10 hot leads the next weekday'}.${a.deposit ? ` The first yes brings a ${usd(a.deposit)} deposit.` : ''}`);
    return end('t_goal', w, lines, { links: near([P.call, P.agency, P.plan]), evidence: [m ? `trading alone covers ${Math.round(100 * m.fair.net_month / G)}% in a fair market.` : '', calls ? `${n0(calls)} calls a month is the size of the work.` : ''].filter(Boolean),
      visual: m ? { kind: 'bars', title: `Toward ${usd(G)} a month`, unit: '$', data: { items: [['Trading, bad', Math.round(m.bad.net_month)], ['Trading, fair', Math.round(m.fair.net_month)], ['Trading, good', Math.round(m.good.net_month)], ...(s ? [[plural(sites, 'site'), sites * s.setup]] : [])] }, from: w.src[0] } : null, follow: ['How do I get my first client?', 'Should I focus on trading or the agency?', 'What should I do next and why?'], result: { goal_usd: G, his_own_number: own, starter_sites_a_month: sites, calls_a_month_estimate: calls || undefined, trading_month_net: m ? { bad: m.bad.net_month, fair: m.fair.net_month, good: m.good.net_month } : undefined, leads: a && a.leads, called: a && a.called } });
  }

  /* ================================================================ 5. trading or the agency: where his hours go */
  async function choose() {
    const w = work(), { W, m, a } = await roads(w); if (!m || !a || !a.starter) return null; const k = await clock(W), c = perClient(a); w.step('Compared them on $, on time and on what you control', '');
    const lines = [`Short answer: put your hours into the agency. ${W.paused ? `Trading asks almost nothing of you until ${W.pause.label}` : 'The bots trade by themselves'}, and more hours do not make it pay more.`,
      `Trading: ${usd(m.fair.net_month)} a month after tax in a fair market, ${usd(m.bad.net_month)} in a bad one (${EST}). Your time does not change that number; the market does.`,
      `Agency: one Starter site is ${usd(a.starter.setup)} + ${usd(a.starter.monthly)} a month, more than ${Math.max(1, Math.floor(a.starter.setup / Math.max(1, m.fair.net_month)))} fair trading months. ${c ? `At 1 yes in ${c} calls (a guess so far) that is about ${Math.round(c * 3 / 60 * 10) / 10} hours of calls.` : ''}`,
      `The honest catch: the agency has ${plural(a.clients || 0, 'client')} and ${a.called ? `${n0(a.called)} calls made` : 'no calls made yet'}, so its odds are untested. 30 calls would tell you more than any page here.`,
      k ? `Keep trading alive with the small thing it needs: the PC and bot on by ${k.by}. Ask Claude for the next click.` : '', 'What would change my mind: a first payout, or 100 calls without one yes.'];
    return end('t_choose', w, lines, { links: near([P.call, P.agency, P.plan]), evidence: [`one site (${usd(a.starter.setup)}) against ${usd(m.fair.net_month)} for a fair trading month.`], visual: { kind: 'bars', title: 'One month, $', unit: '$', data: { items: [['Trading, bad', Math.round(m.bad.net_month)], ['Trading, fair', Math.round(m.fair.net_month)], ['One website', a.starter.setup]] }, from: w.src[0] }, follow: ['How do I get my first client?', 'Is trading worth it?', 'Show me your work'], result: { pick: 'agency for his hours', points: lines.slice(1).filter(Boolean) } });
  }

  /* ================================================================ 6. is it worth it */
  async function worth() {
    const w = work(), W = await world(), m = await money(w), r = await record('ATLAS', w), l = await record('LIT', w); if (!m) return null; const f = W.rows.find((x) => x.funded); w.step(`Read ${plural(W.rows.length, 'account')}`, 'mffu'); w.cite(C.acctSrc(W).from);
    const paid = /trading paid (\$[\d,]+) in (\d{4})/i.exec(JSON.stringify(arr(W.goals.rules))), bought = arr(W.goals.ladder).filter((x) => x.status === 'done' && num(x.usd) < 0), pr = obj(obj(await get('business/plan.json')).prices);
    const real = (r ? r.usd : 0) + (l ? l.usd : 0); w.step('Compared what came in with what it costs', '');
    const lines = [`Short answer: not proven yet, and cheap to find out.${paid ? ` Trading has paid you ${paid[1]} in real money in ${paid[2]}.` : ''}`,
      f ? `What you have: ATLAS funded shows ${usd(f.bal, true)}, ${usd(f.go)} from the first payout. It is not money until MFFU pays it.` : '',
      r && l ? `The real trades: ATLAS ${usd(r.usd, true)} (one trade made ${usd(r.best.usd, true)}), LIT ${usd(l.usd, true)}. Together ${usd(real, true)} in the trade journal, on accounts, not in your pocket.` : '',
      `The odds, ATLAS alone for 6 months: some payout in ${Math.round(100 - m.fair.no_pay_6m)} of 100 runs in a fair market, ${Math.round(100 - m.bad.no_pay_6m)} of 100 in one like 2021-25.`,
      pr.builder25k ? `The cost: a lost 25K eval is ${usd(pr.builder25k)} to buy again, a 50K ${usd(pr.builder50k)}. Small, as long as you keep your rule of no new eval until one is lost.` : bought.length ? `The cost so far on file: ${usd(-sum(bought.map((x) => x.usd)))}.` : '',
      `When to call it: if ATLAS trades again and 6 months bring no payout. That happens in ${Math.round(m.fair.no_pay_6m)} of 100 fair-market runs and ${Math.round(m.bad.no_pay_6m)} of 100 bad ones, so it would point to the bad market. Until then your hours are worth more in the agency than at the chart.`];
    return end('t_worth', w, lines, { links: near([P.plan, P.mffu, P.journal]), evidence: [`${Math.round(100 - m.fair.no_pay_6m)} against ${Math.round(100 - m.bad.no_pay_6m)} in 100 for any payout.`], visual: { kind: 'bars', title: 'Any payout in 6 months, of 100 runs', unit: '', data: { items: [['Good', Math.round(100 - m.good.no_pay_6m)], ['Fair', Math.round(100 - m.fair.no_pay_6m)], ['Bad', Math.round(100 - m.bad.no_pay_6m)]] }, from: 'Money plan' }, follow: ['Should I focus on trading or the agency?', 'What could go wrong?', 'Show me your work'], result: { short: lines[0], points: lines.slice(1).filter(Boolean) } });
  }

  /* ================================================================ 7. what could go wrong, worst first */
  async function risks() {
    const w = work(), W = await world(), k = await clock(W), m = await money(w), a = await agency(w), rs = W.rows.filter((r) => r.room != null).sort((x, y) => x.room / x.max - y.room / y.max), t = rs[0], out = []; w.step(`Read ${plural(W.rows.length, 'account')} and their clocks`, 'mffu'); w.cite(C.acctSrc(W).from);
    if (k) out.push(`A missed trade by ${k.by}: MFFU can close ${list(k.c.names)}.${k.stake ? ` That costs ${k.stake}.` : ''} It is ${k.days <= 0 ? 'today' : k.days === 1 ? 'tomorrow' : `${k.days} days away`} and fully in your hands. Ask Claude for the next click.`);
    if (m) out.push(`A market like 2021-25: ATLAS alone makes ${usd(m.bad.usd_month)} a month instead of ${usd(m.fair.usd_month)}, and the test loses its funded account ${Math.round(m.of('REF', 'atlas').lost_6m)} in 100 times. Nobody can see it coming; your buying rule caps the cost.`);
    if (t) { const x = m && m.of('H2', t.key).lost_6m; out.push(`${t.name} has ${usd(t.room)} room left.${x != null ? ` The test loses it ${Math.round(x)} in 100 times even in a fair market.` : ''} Count on it for nothing.`); }
    if (a && !a.clients) out.push(`No second income yet: ${a.leads ? `${n0(a.leads)} leads, ${a.called ? `${n0(a.called)} called` : 'none called'}` : 'no clients'}. If trading pays nothing, nothing else does either.`);
    if (!out.length) return null; w.step('Ranked them: soonest and most certain first', '');
    return end('t_risks', w, [k ? 'The biggest one has a date on it.' : 'Worst first:', ...out.map((x, i) => `${i + 1}. ${x}`)], { links: near([P.mffu, P.plan, P.call]), evidence: ['how soon it is, then how likely.'], visual: t ? { kind: 'compare', title: 'Room left', unit: '$', data: { items: rs.map((r) => ({ name: r.name, value: Math.round(r.room), max: r.max })) }, from: C.acctSrc(W).from } : null, follow: ['What should I do next and why?', 'Which account should I focus on?', 'Show me your work'], result: { risks: out } });
  }

  /* ================================================================ 8. the first client, in steps */
  async function client(kind) {
    const w = work(), a = await agency(w), s = await get('agency/callscript.json'); if (!a || !a.starter) return null; if (s) w.step('Read the call script', 'callscript'); const c = perClient(a), now = canCall(); w.step('Worked out how many calls one yes takes', '');
    const st = [a.waiting ? `Approve or skip the ${a.waiting} drafts, about ${a.waiting} minutes.` : '', `Call 10 hot leads${now ? ' now' : ', weekdays 10 AM to 6 PM'}. No website = the easiest yes. The call script has the words.`, 'Show the free sample of their own site on the call.', `Offer the Starter site: ${usd(a.starter.setup)} + ${usd(a.starter.monthly)} a month.`, a.deposit ? `First yes: take the ${usd(a.deposit)} deposit before you build.` : ''].filter(Boolean);
    const lines = [`Short answer: ${c ? `about ${c} calls, near ${Math.round(c * 3 / 60 * 10) / 10} hours of talking, is one client at today's guess of 1 yes in ${c}.` : 'call the hot leads first.'}`, ...st.map((x, i) => `${i + 1}. ${x}`), `Where you are: ${a.leads ? `${n0(a.leads)} leads, ${a.hot ? `${a.hot} hot, ` : ''}${a.called ? `${n0(a.called)} called` : 'none called yet'}` : 'no lead list'}, ${plural(a.clients || 0, 'client')}. The calls are the only missing part.`, `After 30 calls the guess becomes your real number. Tell me how many said yes and I redo the plan.`];
    return end(kind || 't_client', w, lines, { links: near([P.call, ['agency/leads/', 'Open the lead list'], P.drafts]), evidence: c ? [`${c} calls per client is the stage odds on the Agency page, an estimate.`] : [], visual: { kind: 'steps', title: 'To the first client', unit: '', data: { items: st.map((t) => ({ t: words1(t, 90), done: false })) }, from: w.src[0] }, follow: ['How do I make $5,000 a month?', 'What do I say on the call?', 'Show me your work'], result: { steps: st, calls_per_client_estimate: c, leads: a.leads, called: a.called } });
  }

  /* ================================================================ 8b. why the week went the way it did */
  async function week(n) {
    const w = work(), j = await get('nq/week_review.json'), l = arr(obj(j).weeks).filter((x) => isObj(x) && obj(x.totals).n != null), i = / last week /.test(n) && l.length > 1 && l[0].current ? 1 : 0, k = l[i]; if (!k) return null;
    const t = []; arr(k.accounts).forEach((a) => arr(a.trades).forEach((x) => { if (x.mode === 'live' && num(x.usd) != null && !C.hidden.test(String(x.bot))) t.push({ ...x, name: a.name }); })); if (!t.length) return null; w.step(`Read the week ${k.label}: ${plural(t.length, 'real fill')}`, 'week'); w.cite(from('Week in review', j.built).from);
    const sg = {}; t.forEach((x) => { const id = x.day + x.in_hm + x.side; (sg[id] = sg[id] || { usd: 0, n: 0, r: [], day: x.day, hm: x.in_hm, bot: x.bot, setup: x.setup, side: x.side, exit: x.exit }).usd += x.usd; sg[id].n++; if (num(x.r) != null) sg[id].r.push(x.r); }); const s = Object.values(sg).sort((a, b) => a.usd - b.usd), tot = k.totals.usd, lost = s.filter((x) => x.usd < -5), worstR = Math.min(0, ...t.map((x) => num(x.r) || 0)), byBot = {}; s.forEach((x) => { byBot[x.bot] = (byBot[x.bot] || 0) + x.usd; });
    w.step('Checked every loss against its planned stop', 'journal'); const run = []; for (const x of l.slice(i)) { if (x.totals.usd < 0) run.push(x); else break; } if (run.length > 1) w.step(`Compared it with the ${plural(run.length - 1, 'week')} before`, 'week');
    const v = await get('nq/hubs/vol.json'), vs = arr(obj(obj(v).rings).vix).filter((x) => arr(k.days).some((d) => d.d === x[0])).map((x) => x[1]); if (vs.length) { w.step('Checked how wild the market was (VIX)', 'vol'); w.cite(from('Volatility weather (CBOE)', v.asof).from); }
    const clean1 = worstR > -1.35, up = tot >= 0;
    const lines = [up ? `Short answer: it was not a losing week. ${k.label} made ${usd(tot, true)} across the accounts.` : `Short answer: ${plural(lost.length, 'signal')} lost ${clean1 ? 'what a stop is planned to cost' : 'more than planned'}, copied to several accounts. ${k.label}: ${usd(tot, true)}, ${plural(t.length, 'fill')}, ${k.totals.wins} won.`,
      ...lost.slice(0, 3).map((x) => `${dn(x.day)}, ${x.hm} ET: ${x.bot} ${String(x.side).toLowerCase()}${x.setup ? ` (${x.setup})` : ''}, ${usd(x.usd, true)} over ${plural(x.n, 'account')}${x.r.length ? `, ${(sum(x.r) / x.r.length).toFixed(1)}R each` : ''}.`),
      `Whose: ${Object.entries(byBot).map(([b, u]) => `${b} ${usd(u, true)}`).join(', ')}.${byBot.LIT == null ? ' LIT did not trade.' : ''}`, !up ? (clean1 ? 'Did anything break? No. Every loss stopped where it was planned (about 1R), so this is the strategy being wrong, not the machine.' : `Did anything break? One loss ran to ${worstR.toFixed(1)}R, past its plan. That one is worth a look.`) : '',
      run.length > 1 ? `The pattern matters more than the week: ${run.length} down weeks in a row, ${usd(sum(run.map((x) => x.totals.usd)), true)} together. ${l[i + run.length] ? `The one before made ${usd(l[i + run.length].totals.usd, true)}.` : ''}` : '', vs.length ? `The market: VIX between ${n0(Math.min(...vs), 1)} and ${n0(Math.max(...vs), 1)}, ${Math.max(...vs) >= 19 ? 'wild on at least one day' : 'calm, so a wild market is not the excuse'}.` : '',
      'What it means: too few trades to call ATLAS broken or fine. Trading is off, so nothing to change today.'.replace('Trading is off, so n', (await world()).paused ? 'Trading is paused, so n' : 'N')];
    return end('t_week', w, lines, { links: near([['nq/week.html', 'Open Week in review'], P.journal]), evidence: [`worst loss ${worstR.toFixed(1)}R against a planned -1R.`], visual: { kind: 'bars', title: 'All accounts by week, $', unit: '$', data: { items: l.slice(0, 5).reverse().map((x) => [String(x.label).split(' - ')[0], Math.round(x.totals.usd)]) }, from: 'Week in review' }, follow: ['Research ATLAS', 'Is trading worth it?', 'Show me your work'], result: { week: k.label, usd: tot, points: lines.slice(1).filter(Boolean) } });
  }

  /* ================================================================ 9. what has to happen before an account pays or passes */
  async function path(n) {
    const w = work(), W = await world(), key = C.accountsIn(n)[0] || 'atlas', r = W.rows.find((x) => x.key === key); if (!r || r.go == null) return null; w.step(`Read ${r.name}`, 'mffu'); w.cite(C.acctSrc(W).from); const k = await clock(W), od = oddsOf(W.goals, key), rec = await record('ATLAS', w), wins = rec && rec.won ? arr(obj(await get('trading/trades.json')).trades).filter((x) => x.src === 'live' && x.bot === 'ATLAS' && x.usd > 5).map((x) => x.usd).sort((a, b) => a - b) : [], won = wins.length ? wins[Math.floor(wins.length / 2)] : null, goalW = r.funded ? 'its first payout' : 'a pass', mine = W.clock.find((x) => x.names.some((y) => y === r.name || (r.key === 'atlas' && /^ATLAS/.test(y)))); if (W.goals.updated) w.cite(from('Goals page', W.goals.updated).from); w.step('Put the gates in order', '');
    const st = [mine ? `Stay open: a keep-alive trade by ${dn(mine.date)}${k && k.c.date === mine.date && k.cut ? `, before ${k.cut}` : ''}.` : '', W.paused ? `Trading comes back: your yes or no, ${W.pause.label} at the earliest.` : '', `Make ${usd(r.go)} more without losing ${usd(r.room)}.${won && won > 50 ? ` The middle winning ATLAS fill so far is ${usd(won)}, so that is about ${Math.max(1, Math.ceil(r.go / won))} of those, after the losers are paid for.` : ''}`, r.funded ? 'Ask MFFU for the payout: $250 at $1,350. After that up to $1,000 at $2,100.' : 'MFFU checks it, then the account is funded and starts at $0. Its own first payout comes after that.'].filter(Boolean);
    const lines = [`${r.name} is ${usd(r.go)} from ${goalW}. In order:`, ...st.map((x, i) => `${i + 1}. ${x}`), od ? `The odds by ${od.by}: ${od.good} in 100 in a market like 2026, ${od.bad} in 100 in one like 2021-25${od.lostGood != null ? `; lost${/atlas/.test(key) ? '' : ' or too low to trade'} first ${od.lostGood} and ${od.lostBad}` : ''}. An estimate, not a promise.` : '', 'The bot does the trading. Your part is the first two.'.replace('the first two', W.paused && mine ? 'the first two' : mine ? 'the first one' : 'to leave it alone')];
    return end('t_path', w, lines, { links: near([P.mffu, P.plan]), evidence: od ? [`${od.good} against ${od.bad} in 100, by kind of market.`] : [], visual: { kind: 'steps', title: `${r.name}: the road`, unit: '', data: { items: st.map((t) => ({ t: words1(t, 90), done: false })) }, from: w.src[0] }, follow: ['Which account should I focus on?', 'What could go wrong?', 'Show me your work'], result: { account: r.name, to_go_usd: Math.round(r.go), room_usd: Math.round(r.room || 0), steps: st } });
  }

  /* ================================================================ 10. several things in one ask */
  async function multi(text) {
    const w = work(), body = String(text).toLowerCase().replace(/^.*?\b(?:check|look at|go (?:through|over)|review|read|run through|look over) /, '').replace(/[?.!]+$/, ' '), ps = PARTS(body).slice(0, 5), out = [], links = []; let priv = false;
    for (const p of ps) { let r = null; if (/^accounts?$/.test(p)) { const v = await accounts(); if (v) { v.steps.forEach((s) => w.step(s, '')); w.cite(C.acctSrc(await world()).from); out.push(`Accounts: ${v.text.split('\n').filter((l) => /^(?:\S+ )+matters most|^Weakest/.test(l)).join(' ')}`); links.push(...v.links.slice(0, 1)); continue; } } for (const q of [`how are my ${p}`, p, `what does the ${p} page say`]) { r = await C.Q(/^(?:accounts?|rapids?)$/.test(p) || q === p || !/^how/.test(q) ? q : `how is the ${p}`); if (r && r.text) break; const g = C.findPage(p); if (g && !g.private) { const x = await read(g.id); if (x && !x.nodata && x.text) { r = { text: x.text, from: x.from, links: x.links, private: x.private }; break; } } }
      if (!r || !r.text) { out.push(`${p[0].toUpperCase() + p.slice(1)}: nothing on file.`); continue; }
      w.step(`Checked ${p}`, ''); w.cite(r.from); priv = priv || !!r.private; links.push(...arr(r.links).slice(0, 1)); out.push(`${p[0].toUpperCase() + p.slice(1)}: ${first(String(r.text).replace(/:\n/g, ': ').replace(/([^.!?])\n/g, '$1. ').replace(/\n/g, ' '), 3)}`); }
    if (out.filter((x) => !/nothing on file/.test(x)).length < 2) return null;
    const nx = await next('', { noPlan: true }), t = nx && nx.result; if (nx) nx.steps.forEach((s) => w.step(s, ''));
    return end('t_multi', w, [...out, t && t.do ? `What matters most: ${low1(t.do)}.${t.do_not_miss ? ` And do not miss ${t.do_not_miss.by}: ${low1(t.do_not_miss.what)}.` : ''}` : ''], { private: priv, links: links.slice(0, 3), follow: ['What should I do next and why?', 'What could go wrong?'], result: priv ? '[shown to him]' : { parts: out, matters_most: t && t.do } });
  }

  /* ---------------------------------------------------------------------------------------------- the door */
  const fresh = () => last && C.now() - last.at < 15 * 60e3 ? last : null;
  const match = (text) => { const n = C.N(text), id = thinkMatch(n, text, fresh()); if (!id && n.trim().split(' ').length > 2) last = null; return id; };      // another subject in between: "why?" is no longer about this one
  async function ask(text) {
    const n = C.N(text), id = thinkMatch(n, text, fresh()), l = last; if (!id) return null;
    try {
      if (id === 't_why') return why(); if (id === 't_then') return await next('', { skip: arr(obj(l && l.x).rest), area: obj(l && l.x).area, minutes: obj(l && l.x).mins });
      return await ({ t_next: () => next(n), t_accts: () => accounts(), t_research: () => research(n), t_goal: () => goal(text), t_choose: choose, t_worth: worth, t_risks: risks, t_client: () => client(), t_path: () => path(n), t_week: () => week(n), t_multi: () => multi(text) }[id])();
    } catch (_) { return null; }
  }
  /* the same jobs as tools for the AI brain: the exact reasoning comes from here, the AI only words it */
  const S = (p, req) => ({ type: 'object', properties: p, required: req || [] }), defs = [
    { name: 'think_next_step', description: 'The one thing he should do next, with the reason ($ or deadline), what he must not miss and what was weighed. Use it for "what should I do", priorities, or when he has some minutes free.', step: 'Weighed your deadlines and your $', parameters: S({ minutes: { type: 'number', description: 'Free minutes, when he says so.' }, area: { type: 'string', enum: ['trading', 'agency'], description: 'Only when he names one.' } }) },
    { name: 'think_research', description: 'Reads several pages and every test on file about one topic, compares them and gives a verdict: "why LIT is losing", "ATLAS", "gamma", "VWAP".', step: 'Researched it across the pages', parameters: S({ topic: { type: 'string', description: 'A few words.' } }, ['topic']) },
    { name: 'think_weigh', description: 'A worked-out comparison with exact numbers. accounts = which account matters most; trading_or_agency = where his hours go; worth_it = is trading paying off; risks = what could go wrong; first_client; month_goal = what a monthly $ goal takes.', step: 'Compared it side by side', parameters: S({ what: { type: 'string', enum: ['accounts', 'trading_or_agency', 'worth_it', 'risks', 'first_client', 'month_goal'] }, usd_a_month: { type: 'number' } }, ['what']) }];
  async function run(name, args) {
    const a = obj(args); let r = null;
    try {
      if (name === 'think_next_step') r = await next('', { noPlan: true, minutes: num(a.minutes), area: /^(trading|agency)$/.test(a.area) ? a.area : null });
      else if (name === 'think_research') r = await research(` research ${C.N(a.topic).trim()} `);
      else if (name === 'think_weigh') r = await ({ accounts: () => accounts(), trading_or_agency: choose, worth_it: worth, risks, first_client: () => client(), month_goal: () => goal(`$${num(a.usd_a_month) || ''}`) }[a.what] || (() => null))();
    } catch (_) { r = null; }
    if (!r) return { result: { error: 'nothing on file for that' } }; const { result, ...x } = r; return { ...x, result: C.fit(C.clean({ says: r.text, ...(isObj(result) ? result : {}), source: r.from })) };
  }
  const pick = (text) => { const id = thinkMatch(C.N(text), text, null); return id === 't_next' ? ['think_next_step', 'think_weigh'] : id === 't_research' ? ['think_research'] : id ? ['think_weigh', 'think_next_step'] : / (?:why|compare|better|worth|priorit\w+|focus|advice|recommend|plan|improve) /.test(C.N(text)) ? ['think_research', 'think_weigh'] : []; };
  return { match, ask, accounts, pack: () => ({ id: 'think', defs, pick, run }) };
}
export default createThinker;
