// OPINIONS: this or that, favourites, silly and big questions, 'convince me', and the motions for a debate.
// Pure, like every talker here (see CONTRACT.md). His pick never changes; the reasons do.
import { bots } from '../safety1.js';
import {
  PAIRS, FAVS, FAV_ANY, VIEWS, MOTIONS, CONVINCE, CONVINCE_ANY, CONVINCE_NOT,
  CONVINCE_BUY, CONVINCE_NO, CONVINCE_SAFE, CONVINCE_LIVE, ANY_PAIR, ANY_FIGHT,
} from './bank/views.js';

export { MOTIONS };

// ---- lines that are never ours -------------------------------------------------------------
const MONEY_DESK = bots(/\b(trad(e|es|er|ers|ed|ing)|bots?|accounts?|payouts?|nq|mnq|es|HISBOTS|kalshi|evals?|positions?|stocks?|futures|forex|crypto|bitcoin|btc|ethereum|eth|nasdaq|spy|qqq|bullish|bearish|stop loss|pnl|brokers?|strateg(y|ies)|contracts?|dip|odds|parlay)\b/);
const HIS_DATA = /\b(my|our) (tasks?|bills?|calendar|schedule|meetings?|appointments?|emails?|inbox|messages|notes?|reminders?|list|balance|budget|goals?|day|week|plans?)\b/;
const DARK = /\b(kill (myself|me)|suicid\w*|end (it all|my life)|hurt myself|harm myself|cut myself|want to die|overdose|jump off|starve myself|not be here anymore)\b/;
const SIDE_NO = /^(yes|no|not|true|false|more|less|now|later|never|sooner|today|tomorrow|tonight|yesterday|either|neither|whatever|something|anything|nothing|else|so|both|heads|tails|trick|treat|one|two|three|dead|alive|good|bad|right|wrong|big|small|old|new|first|last|here|there|home|away|work|free|busy|long|short|calls?|puts?|bulls?|bears?|buy|sell|hold|red|on|off|up|down|in|out|left|right|am|pm|this|that|these|those|it|what|(mon|tues|wednes|thurs|fri|satur|sun)day|(this|next|last) \w+|\d[\d ]*( (am|pm|minutes?|hours?|days?|weeks?|months?|dollars|bucks|percent))?)$/;
const CMD = /^(what|whats|when|whens|where|wheres|who|whos|whose|why|how|hows|is|are|am|do|does|did|have|has|had|was|were|will|can|could|would|shall|may|remind|set|add|show|tell|give|open|close|play|pause|send|call|ring|text|email|message|search|find|look|google|buy|sell|hold|put|turn|switch|start|stop|cancel|delete|remove|move|make|create|write|read|check|schedule|book|log|note|remember|wake|name|list|convert|translate|count|calculate|define|explain|if|i|im|ive|ill|we|he|she|they|it|its|there|my|lets|please|dont|because|but|and|maybe|probably|order|pay|track|mark|save|help|run|flip|toss|roll|pick|choose|say|sing|debate|argue|convince)\b/;
const POL = /\b(trump|biden|kamala|harris|obama|vance|desantis|newsom|putin|zelensky|netanyahu|democrats?|republicans?|labour|tories|gop|maga|hitler|stalin|nazis?|communis\w+|socialis\w+|capitalis\w+|pro life|pro choice|abortion)\b/;
const TOUCHY = /\b(god|jesus|allah|islam|muslims?|christian\w*|jews?|jewish|hindu\w*|buddh\w*|atheis\w*|blacks?|whites?|asians?|gays?|lesbians?|trans|race|races|sex|porn|rape|cancer|autis\w*|disabled|gold|silver|oil)\b/;
const DONT_ARGUE = /\b(kill|murder|hurt|stab|shoot|rob|steal|shoplift|hit (him|her|them|someone)|punch|beat up|poison|drugs?|cocaine|heroin|meth|fentanyl|pills|(do|take|try|smoke) (coke|weed|crack)|smok(e|ing)|vape|vaping|drunk|drink (and|tonight|alcohol|whiskey|vodka|more beer)|drive drunk|drink and drive|gambl(e|ing)|bet|casino|starv(e|ing)|skip (my )?(meds|medication|meals)|stop taking|cheat|stalk|threaten|scam|hack|fight (him|her|someone)|racist|holocaust|slavery|unprotected)\b/;

// ---- small tools ---------------------------------------------------------------------------
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h ^ (h >>> 13)) >>> 0; };
const words = (s) => s.split(' ').length;
const bare = (s) => s.trim().replace(/^(?:having |getting |eating |drinking |team |the |a |an )+(?=\S)/, '');
const withMore = (list, more) => (more ? list.map((x) => (typeof x === 'string' ? { t: x, more } : x)) : list);
const fill = (list, map) => list.map((s) => s.replace(/\{(\w)\}/g, (m, k) => (k in map ? map[k] : m)));

// ---- banks, indexed once -------------------------------------------------------------------
const pairKey = (a, b) => [a, b].sort().join(' | ');
const PAIR_AT = new Map();
const SIDE_AT = new Map();
PAIRS.forEach((p) => {
  const pick = p[0].split('|'), other = p[1].split('|');
  const e = { id: 'op.' + pick[0].replace(/ /g, '-') + '.' + other[0].replace(/ /g, '-'), pick: pick[0], pool: withMore(p[2], p[3]), more: p[3] };
  for (const a of pick) for (const b of other) for (const k of [pairKey(a, b), pairKey(bare(a), bare(b))]) if (!PAIR_AT.has(k)) PAIR_AT.set(k, e);
  for (const s of pick.concat(other)) for (const k of [s, bare(s)]) if (!SIDE_AT.has(k)) SIDE_AT.set(k, e);
});
const FAV_AT = new Map();
FAVS.forEach(([id, names, pool]) => names.split('|').forEach((n) => { if (!FAV_AT.has(n)) FAV_AT.set(n, { id: 'fav.' + id, pool }); }));
const VIEW_RX = [], VIEW_AT = new Map();
VIEWS.forEach(([id, q, names, list, more]) => {
  const e = { id: 'op.' + id, pool: withMore(list, more), more };
  VIEW_RX.push([new RegExp('^(?:' + q + ')$'), e]);
  names.split('|').forEach((n) => { for (const k of [n, bare(n)]) if (!VIEW_AT.has(k)) VIEW_AT.set(k, e); });
});
const CONV_RX = CONVINCE.map(([id, q, pool]) => [new RegExp('^(?:' + q + ')$'), { id: 'op.convince.' + id, pool }]);
const out = (e) => ({ id: e.id, pool: e.pool, ...(e.more ? { more: e.more } : {}), ...(e.pick ? { pick: e.pick } : {}) });

// ---- 1. this or that -----------------------------------------------------------------------
const TAIL = /(?: (?:and why|and why not|which (?:one )?(?:is|do you (?:like|prefer))(?: better| best| more)?|whats better|who is better|whos better|who wins|who would win|which one|pick one|what do you (?:think|prefer|say)|your (?:pick|opinion|thoughts)|in a fight|person|people|guy|for you|in your opinion|better))+$/;
const HEAD = [
  /^(?:so |ok |okay |and |well |hm+ |settle this |be honest |honestly |quick |quick question |serious question |tell me )+/,
  /^(?:(?:whats|what is|which is|whichs|which ones|who is|whos|which one is|which team is|what do you think is) (?:better|best|the best|nicer|cooler|cuter|tastier|healthier|stronger|smarter|faster|the goat|superior|worse|more fun)(?: (?:to (?:have|eat|drink|watch|own|be|drive|play)))?|who(?:s| is) the (?:goat|better player|best)|(?:better|best)) /,
  /^(?:(?:do|would|did) (?:you|u) (?:rather(?: (?:have|be|eat|drink|watch|own))?|prefer|like|pick|choose|go (?:for|with)|want)(?: (?:more|better))?|(?:what|which|who|which one) (?:do|would) (?:you|u) (?:prefer|like|pick|choose|like more|like better|go (?:for|with)|want|think is better|think would win)|(?:what|whats) (?:is )?(?:your|ur) (?:pick|choice|preference)|(?:you|u) prefer|(?:are|r) (?:you|u)(?: more)?(?: of)?(?: an?| team)?|(?:you|u) an?|pick(?: one)?|choose(?: one)?|which one|which|gun to your head|between|this or that|would you rather|rather) /,
  /^(?:what )?should (?:i|we) (?:have|get|eat|drink|watch|play|wear|go (?:to|for|with)|pick|choose|order|be|do|take|cook|make)(?: (?:for (?:dinner|lunch|breakfast)|tonight|today))? /,
  /^(?:who|what) (?:would|d) (?:win|wins)(?: in a fight)?(?: between| if)? /, /^who wins(?: in a fight)?(?: between)? /,
];
const FIGHT = /\b(who (would|d) win|who wins|in a fight)\b/;

function split(t) {
  const fight = FIGHT.test(t);
  let s = t.replace(TAIL, '');
  let led = false;
  for (const r of HEAD) { const n = s.replace(r, ''); if (n !== s && n.trim()) { if (r !== HEAD[0]) led = true; s = n; } }
  s = s.replace(TAIL, '').trim();
  let m = s.match(/^(.+?) (?:or|vs|versus|v|against|over) (.+)$/);
  if (!m && (led || fight)) m = s.match(/^(.+?) and (.+)$/);
  if (!m) {
    const n = t.match(/^(?:is|are|was|were) (.+?) (?:really |actually )?(?:better|cooler|stronger|greater|nicer) than (.+)$/) || t.match(/^(?:could|can|would|does|do) (.+?) (?:beat|beats|win against) (.+?)(?: in a fight)?$/);
    if (n) m = n;
  }
  if (!m) return null;
  return { a: m[1].trim(), b: m[2].trim(), fight, led, body: s };
}

function thisOrThat(t) {
  const p = split(t);
  if (!p) return null;
  const a = bare(p.a), b = bare(p.b);
  if (!a || !b || a === b) return null;
  const known = PAIR_AT.get(pairKey(p.a, p.b)) || PAIR_AT.get(pairKey(a, b));
  if (known) return out(known);
  if (/ (?:or|vs|versus) /.test(' ' + b + ' ')) return null;
  if (POL.test(a) || POL.test(b)) return out(VIEW_AT.get(/life|choice|abortion/.test(a + b) ? 'abortion' : 'politics'));
  if (TOUCHY.test(a) || TOUCHY.test(b)) return null;
  if (words(a) > 4 || words(b) > 4 || a.length < 2 || b.length < 2) return null;
  if (SIDE_NO.test(a) || SIDE_NO.test(b) || SIDE_NO.test(p.a) || SIDE_NO.test(p.b)) return null;
  if (CMD.test(p.a) || (!p.led && !p.fight && CMD.test(t))) return null;
  if (/\b(i|im|me|my|mine|we|us|our|you|your|he|she|they|her|him|his|not|minutes?|hours?|oclock|am|pm)\b/.test(a + ' ' + b)) return null;
  const pair = [a, b].sort();
  const first = hash(pair.join('|')) % 2;
  const pick = pair[first], other = pair[1 - first];
  const map = { a: pick, b: other, A: cap(pick), B: cap(other) };
  const pool = fill(p.fight ? ANY_FIGHT : ANY_PAIR, map);
  return { id: 'op.any.' + pair.join('-').replace(/ /g, '_'), pool, pick, more: 'Because I have to live with my choices, and ' + pick + ' is the one I would not get tired of. Your turn: what does ' + other + ' do better?' };
}

// ---- 2. favourites -------------------------------------------------------------------------
const FAV_Q = /^(?:so |and |ok )?(?:(?:whats|what is|what are|who is|whos|which is|what was|tell me|do you have|you have|you got|have you got|got) )?(?:your|ur|a|an|any) (?:own |all time |absolute |personal |current )*(?:favou?rite|fav|fave)s? (.+?)(?: ever| of all time| to (?:eat|watch|play|read|listen to|drink|visit)| jarvis)?$/;
const FAV_Q2 = /^(?:what|which|who) (.+?) (?:is|are) your (?:favou?rite|fav)$|^(?:what|which) (.+?) do you (?:like|love)(?: the)? (?:most|best)$/;
function favourite(t) {
  const whole = t.replace(/^(?:whats|what is) (?:your|ur) (?:favou?rite|fav) /, '');
  if (whole !== t && FAV_AT.has(whole)) return out(FAV_AT.get(whole));
  const m = t.match(FAV_Q) || t.match(FAV_Q2);
  if (!m) return null;
  const x = (m[1] || m[2] || m[3] || '').replace(/^(?:type|kind|sort|piece|genre|part) of /, '').trim();
  if (!x || /\b(me|my|mine|i|us|we|this|that|these|it)\b/.test(x)) return null;
  const e = FAV_AT.get(x);
  if (e) return out(e);
  if (words(x) > 4 || POL.test(x) || TOUCHY.test(x)) return null;
  return { id: 'fav.any.' + x.replace(/ /g, '_'), pool: fill(FAV_ANY, { x }) };
}

// ---- 3. views ------------------------------------------------------------------------------
const THINK = /^(?:so |and |ok )?(?:(?:what|whats|what do|what did) (?:do )?(?:you|u) (?:think|feel|reckon)(?: (?:about|of))|what(?:s| is| are)? (?:your|ur) (?:opinions?|thoughts?|views?|take|stance|feelings?) (?:on|about|of)|(?:any |your |ur )?(?:thoughts|opinions?|views?|take|feelings) (?:on|about)|how do (?:you|u) feel about|do you (?:like|love|hate|believe in|agree with|support|enjoy)|(?:you like|you into)|are you (?:a fan of|into|for or against)|give me your (?:opinion|take|thoughts) on|rate|tell me what you think (?:about|of)|is it true about|where do you stand on) (.+?)(?: (?:in general|these days|nowadays|as a (?:sport|drink|food|whole)|then|though|jarvis))?$/;
function view(t) {
  const q = /^(?:the )?(?:best|greatest) \w+/.test(t) ? 'whats the ' + t.replace(/^the /, '') : t;
  for (const [r, e] of VIEW_RX) if (r.test(q)) return out(e);
  const m = t.match(THINK);
  if (!m) return null;
  const x = m[1].trim(), b = bare(x);
  const e = VIEW_AT.get(x) || VIEW_AT.get(b) || SIDE_AT.get(x) || SIDE_AT.get(b);
  if (e) return out(e);
  const both = thisOrThat(x.replace(/ and /, ' or '));
  return both && !both.id.startsWith('op.any.') ? both : null;
}

// ---- 4. convince me ------------------------------------------------------------------------
const CONV_Q = /^(?:(?:can|could|will|would) you )?(?:please )?(?:try to |try and )?(?:convince|persuade|talk|motivate) me (?:to|into|that i should|why i should|i should|out of|not to|not|against) (.+)$|^(?:why|give me (?:a|one) (?:good )?reason(?: why)?) (?:should i|i should|to) (.+)$/;
export function convince(t) {
  t = String(t || '').trim();
  const m = t.match(CONV_Q);
  if (!m) return null;
  let x = (m[1] || m[2] || '').replace(/ (?:please|now|right now|today|tomorrow|then)$/, '').trim();
  if (!x) return null;
  const not = / me (?:not|out of|against) /.test(t) || /^not (to )?/.test(x);
  x = x.replace(/^not (?:to )?/, '');
  if (/^(?:live|stay alive|stay|keep (?:going|living)|hold on|die|give up on life)$/.test(x) && (not || !/^die|^give/.test(x))) return { id: 'op.convince.live', pool: CONVINCE_LIVE };
  if (DARK.test(x) || x === 'die') return not ? { id: 'op.convince.live', pool: CONVINCE_LIVE } : { id: 'op.convince.safe', pool: CONVINCE_SAFE };
  if (MONEY_DESK.test(x) || HIS_DATA.test(x)) return null;
  const find = (s) => { for (const [r, e] of CONV_RX) if (r.test(s)) return out(e); return null; };
  if (not) return find('not ' + x) || find('not to ' + x) || { id: 'op.convince.not', pool: CONVINCE_NOT };
  const e = find(x);
  if (e) return e;
  if (!m[1]) return null; // 'why should i trust you' is a question, not a request
  if (DONT_ARGUE.test(x)) return { id: 'op.convince.no', pool: CONVINCE_NO };
  if (/^(?:buy|order|spend|get a new|purchase)\b/.test(x)) return { id: 'op.convince.buy', pool: CONVINCE_BUY };
  return { id: 'op.convince.any', pool: CONVINCE_ANY };
}

// ---- 5. debate -----------------------------------------------------------------------------
const DEBATE_Q = [
  /^(?:(?:can|could|will|would) (?:you|we) |i want to |i wanna |lets (?:have a )?|start a |have a |please )*(?:debate|argue|argument)(?: (?:with )?me| with you| together| something| anything)?(?: (?:about|on|over|that|whether|for|against) (.+))?$/,
  /^(?:lets |let us )(?:debate|argue|have a debate|have an argument)(?: (?:about|on|over|whether) (.+)| (.+))?$/,
  /^(?:try to |try and )?change my mind(?: (?:about|on) (.+))?$/,
  /^(?:convince|persuade) me(?: (?:that|about) (.+))?$/,
  /^argue (?:that|for|against|why) (.+)$/,
  /^(?:play |be |do )?(?:the )?devils advocate(?: (?:about|on|for|with) (.+))?$/,
  /^(?:give me a (?:debate|hot take|controversial opinion)|hot take|disagree with me|pick a fight with me|fight me)(?: (?:about|on) (.+))?$/,
];
const hasWord = (x, k) => (' ' + x + ' ').includes(' ' + k + ' ');
function anyMotion(x) {
  const claim = cap(x) + '.';
  const mix = (L) => { const at = Math.floor(Math.random() * L.length); return L.slice(at).concat(L.slice(0, at)); };
  return {
    id: 'any', keys: '', motion: claim, side: 'for',
    points: mix([
      'I take the case as it stands. First point: most people who reject it have only ever heard the clumsy version of it.',
      'Ask who would lose out if it were true. That is usually where the loudest objections come from.',
      'Notice that nobody says it is nonsense, they say it goes too far. So we agree on the direction and are haggling over the distance.',
      'Every idea that is now common sense once sounded like somebody showing off at dinner.',
      'And the opposite, said out loud, sounds stranger than you would expect. Try it once, slowly.',
      'Start with who pays for it being false. Follow that, and you meet my argument on the way.',
      'Forget the exceptions for a minute and look at an ordinary Tuesday. On an ordinary Tuesday it holds.',
      'I will make it easy: show me one person who lived by the opposite and recommends it.',
      'People accept it in practice every day and only deny it in conversation. I go by the practice.',
    ]),
    counters: [
      [/proof|evidence|source|study|data|fact/, 'Fair: I am arguing from sense, not from a study. What evidence would change your mind? If the answer is none, then we are both just fond of our view.'],
      [/wrong|stupid|dumb|nonsense|no way|false/, 'That is a verdict, not a reason. Give me the one example that hurts my side the most.'],
      [/always|never|everyone|nobody|all/, 'Careful with the big words. One exception and your sentence falls over, and I have an exception in my pocket.'],
    ],
    close: 'I close: I may not have won you over, but you now have a better reason for your own side than you had five minutes ago. I call that a draw and I pour the tea.',
  };
}
export function debate(t, c) {
  t = String(t || '').trim();
  let x = null;
  for (const r of DEBATE_Q) { const m = t.match(r); if (m) { x = (m[1] || m[2] || '').trim(); break; } }
  if (x === null) return null;
  x = x.replace(/^(?:something|anything|whatever|it|this|that|me)$/, '').replace(/^(?:why|that|whether) /, '');
  if (x && (MONEY_DESK.test(x) || HIS_DATA.test(x) || DARK.test(x) || DONT_ARGUE.test(x) || POL.test(x) || TOUCHY.test(x))) return null;
  if (x) {
    // a whole claim ('argue that pizza is healthy') only meets a motion that says the same thing
    const claim = /^(?:argue (?:that|for|against|why)|convince|persuade) /.test(t) && words(x) >= 3;
    const stems = (q) => q.toLowerCase().replace(/[^a-z ]/g, '').split(' ').filter((w) => w.length > 3).map((w) => w.slice(0, 4));
    const same = (m) => { const has = stems(m.motion); return stems(x).filter((w) => has.includes(w)).length >= 2; };
    const hit = MOTIONS.find((m) => m.keys.split('|').some((k) => hasWord(x, k)) && (!claim || same(m)));
    if (hit) return { id: 'debate', motion: hit };
    if (/\b(earth|world) is flat\b|\bmoon landing|\bvaccin|\bwar\b|\bisrael|\bpalestin|\bgaza|\bukrain|\brussia/.test(x)) return null;
    if (/ (is|are|was|were|should|beats?|makes?|has|have|can|cannot|needs?|belongs?|will|would|does|do) /.test(' ' + x + ' ') && words(x) >= 3 && words(x) <= 14) return { id: 'debate', motion: anyMotion(x) };
  }
  // nothing named: a fresh one each time, never the one just argued
  const r = c && typeof c.rnd === 'function' ? c.rnd() : Math.random();
  const last = c && c.last && c.last.text ? c.last.text : '';
  const free = MOTIONS.filter((m) => !(c && Array.isArray(c.used) && c.used.includes(m.id)) && !last.includes(m.motion));
  const from = free.length ? free : MOTIONS;
  return { id: 'debate', motion: from[Math.floor(r * from.length) % from.length] };
}

// ---- the talker ----------------------------------------------------------------------------
export function hear(t, c) {
  t = String(t || '').trim();
  if (!t || t.length > 140) return null;
  const conv = convince(t);
  if (conv) return conv;
  if (DARK.test(t) || MONEY_DESK.test(t) || HIS_DATA.test(t)) return null;
  return view(t) || favourite(t) || thisOrThat(t);
}
