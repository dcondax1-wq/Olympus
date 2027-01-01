// JARVIS ACT, part two (wave 12-26, lane j-act): the everyday things he does for real on this phone. act.js owns the "yes", the saving, the reading
// back and the undo; this file only reads his words (readMore) and says exactly what would change (createMore().build) or what is there (.read).
// No DOM, no network, no storage of its own. Private by nature: act.js marks every answer private.
//
//   readMore(seg, W, P, today) -> draft | null     draft.now  = started at once (timers, the stopwatch: nothing he keeps is changed; undo stops them)
//                                                  draft.read = an answer, nothing is changed        anything else = a write that waits for his "yes"
//   Stores: timers 'jarvis.timers.v1' { v, timers: [{ id, label, dur, end, left }], watch: [{ id, start, acc, run }] } (left != null = paused),
//   his own money 'ren.money.v1' (renaissance/fincore.js: spend / income / goals, typed by him, this phone only), named lists = a Planner task with
//   a checklist (so the Planner shows the same list), habits / wins / waiting / focus / top three = the Planner's own (renaissance/plancore.js).
// Plain ES2020, no regex lookbehind.

/** "on food" also counts what he logged as lunch or coffee */
const GROUP = [[/^(?:food|eating(?: out)?)$/i, /\b(?:food|lunch|dinner|breakfast|brunch|coffee|snacks?|pizza|restaurant|takeout|groceries|grocery|burger|sushi|tacos?|drinks?|chipotle|mcdonald'?s|starbucks|wawa|doordash|uber eats)\b/i], [/^(?:the )?(?:car|my car|transport(?:ation)?)$/i, /\b(?:car|gas|parking|tolls?|uber|lyft|oil change|tires?|car wash|train|bus)\b/i]];
export const TIMER_KEY = 'jarvis.timers.v1', MONEY_KEY = 'ren.money.v1';
const arr = (x) => (Array.isArray(x) ? x : []);
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
const cut = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n || 200);
const unq = (s) => cut(s, 400).replace(/^["']+|["']+$/g, '').replace(/[.!,;:]+$/, '').trim();
const andList = (l) => (l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0] || '');
const plural = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;

/* ------------------------------------------------------------------------------------------------ lengths of time */
const NW = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, 'twenty five': 25, 'twenty-five': 25, thirty: 30, forty: 40, 'forty five': 45, 'forty-five': 45, fifty: 50, sixty: 60, ninety: 90 };
const NX = '(\\d+(?:\\.\\d+)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty[- ]five|twenty|thirty|forty[- ]five|forty|fifty|sixty|ninety)';
const UX = '(hours?|hrs?|hr|h|minutes?|mins?|min|m|seconds?|secs?|sec|s)';
const nOf = (x) => (/^\d/.test(x) ? +x : NW[x.toLowerCase()] || 1), uOf = (u) => (/^h/i.test(u) ? 3600e3 : /^s/i.test(u) ? 1e3 : 60e3);
/** "1 hour 30 minutes", "half an hour", "an hour and a half", "90 sec", "1h30", "10:00" -> { ms, rest } | null */
export function readDur(src) {
  let s = ' ' + cut(src, 300) + ' ', ms = 0, hit = false; const eat = (rx, f) => { const m = new RegExp(rx, 'i').exec(s); if (!m) return false; const v = f(m); if (!v) return false; ms += v; hit = true; s = s.slice(0, m.index) + ' ' + s.slice(m.index + m[0].length); return true; };
  if (!eat('\\s(?:an? )?(?:hour and a half|1 and a half hours?)(?=\\W)', () => 90 * 60e3) && !eat('\\shalf (?:an? )?hour(?=\\W)', () => 30 * 60e3) && !eat('\\s(\\d{1,2})h ?(\\d{1,2})m?(?=\\W)', (m) => +m[1] * 3600e3 + +m[2] * 60e3) && !eat('\\s(\\d{1,2}):(\\d{2})(?::(\\d{2}))?(?! ?[ap]m)(?=\\W)', (m) => (m[3] ? +m[1] * 3600e3 + +m[2] * 60e3 + +m[3] * 1e3 : +m[1] * 60e3 + +m[2] * 1e3)))
    for (let i = 0; i < 3; i++) if (!eat(`${i ? '\\s(?:and )?' : '\\s'}${NX}(?: and a (half))?[- ]?${UX}(?:'s?)?(?=\\W)`, (m) => (nOf(m[1]) + (m[2] ? 0.5 : 0)) * uOf(m[3]))) break;
  return hit ? { ms: Math.round(ms), rest: s.replace(/\s+/g, ' ').trim() } : null;
}
export function durWords(ms) {
  const s = Math.max(0, Math.round(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s % 60, out = [];
  if (h) out.push(plural(h, 'hour')); if (m) out.push(plural(m, 'minute')); if ((x && !h) || !out.length) out.push(plural(x, 'second')); return andList(out);
}
const leftWords = (ms) => { const s = Math.max(0, Math.ceil(ms / 1000)); return s >= 600 ? durWords(Math.round(s / 60) * 60e3) : durWords(s * 1000); };

/* ------------------------------------------------------------------------------------------------ things, dollars, days gone by */
const FOOD = /^(?:some |more |a |an |the |\d+ |a (?:dozen|gallon of|loaf of|bag of|box of|pack of|bottle of|carton of|can of|jar of) |(?:dozen|gallon of|loaf of|bag of|box of|pack of|bottle of|carton of|can of|jar of) )*(?:(?:whole|almond|oat|skim|chocolate|ground|orange|apple|paper|toilet|dish|laundry|trash|ice|peanut|olive|hot|sour|cream|greek|frozen|fresh|organic|brown|white|dog|cat|protein|sweet|green|red|black|diet|sparkling|deli|string|cottage|soy|hand|body|baby|energy|bbq|pasta|tomato|chicken|coffee|cooking|vegetable|maple|mac and) )*(?:milk|eggs?|bread|butter|cheese|yogurt|yoghurt|cream|creamer|chicken|beef|steaks?|pork|bacon|sausages?|turkey|ham|fish|salmon|tuna|shrimp|rice|pasta|spaghetti|noodles|flour|sugar|salt|pepper|salt and pepper|oil|vinegar|ketchup|mustard|mayo|sauce|salsa|hummus|chips|chips and salsa|crackers|cookies|cereal|oats|oatmeal|granola|bars?|nuts|almonds|apples?|bananas?|oranges?|lemons?|limes?|grapes|berries|strawberries|blueberries|avocados?|tomato(?:es)?|potato(?:es)?|onions?|garlic|carrots?|broccoli|spinach|lettuce|salad|peppers?|mushrooms?|cucumbers?|corn|beans|soup|juice|water|soda|coke|gatorade|coffee|tea|beer|wine|ice|syrup|honey|jam|jelly|half and half|tortillas?|bagels?|buns|rolls|pizza|meat|fruits?|vegetables|veggies|snacks|food|towels|paper|napkins|soap|shampoo|toothpaste|deodorant|detergent|sponges?|bags|wipes|diapers|batteries|tissues|foil|powder|shakes?|drinks|groceries)$/i;
const KEEP = [/\bmac (?:and|&|n) cheese\b/ig, /\bsalt (?:and|&) pepper\b/ig, /\bhalf (?:and|&) half\b/ig, /\bpeanut butter (?:and|&) jelly\b/ig, /\bchips (?:and|&) salsa\b/ig, /\bfish (?:and|&) chips\b/ig, /\bblack (?:and|&) white\b/ig];
/** "milk, eggs and mac and cheese" -> ['Milk', 'Eggs', 'Mac and cheese'] */
export function splitItems(src) {
  let s = String(src || ''); for (const rx of KEEP) s = s.replace(rx, (x) => x.replace(/\s(?:and|&|n)\s/i, ' \u0002 '));
  const out = []; for (const x of s.split(/\s*(?:[,;\n]|\s(?:and|&|plus)\s)\s*(?:and\s+|also\s+)?/i)) { const t = unq(x.replace(/\u0002/g, 'and')).replace(/^(?:some|the|and|also) /i, ''); if (t && !out.some((y) => y.toLowerCase() === t.toLowerCase())) out.push(cap(cut(t, 120))); } return out.slice(0, 40);
}
const isFood = (l) => l.length > 0 && l.every((x) => FOOD.test(x));
const STORE = /^(?:the )?(?:grocery|groceries|shopping|food|store|supermarket|costco|walmart|target|market)(?: shopping| store)?$/i;
/** a list's name as he says it -> { key, title } */
export function listName(raw) { const n = unq(raw).replace(/^(?:my|the|our|a|an|new) /i, '').replace(/ ?list$/i, '').trim(); if (!n || STORE.test(n)) return { key: 'groceries', title: 'Groceries' }; return { key: n.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), title: cap(cut(n, 40)) + ' list' }; }
const PLAINLIST = /^(?:my|the|our|to-?do|to do|task|tasks|day|daily|planner|today'?s?|tomorrow'?s?|(?:mon|tues|wednes|thurs|fri|satur|sun)day'?s?|calendar|schedule|personal|watch|bot|account|price|call|lead|mailing|email|do not call|bill|bills)$/i;

const AM = '(?:\\$ ?(\\d[\\d,]*(?:\\.\\d{1,2})?)(k\\b)?|(\\d[\\d,]*(?:\\.\\d{1,2})?)(k)? ?(?:dollars|bucks|usd)\\b)', AMB = '(?:\\$ ?)?(\\d[\\d,]*(?:\\.\\d{1,2})?)(k\\b)?(?: ?(?:dollars|bucks|usd)\\b)?';
const money = (a, k) => { const n = Number(String(a).replace(/,/g, '')) * (k ? 1000 : 1); return Number.isFinite(n) && n > 0 && n < 1e7 ? Math.round(n * 100) / 100 : null; };
const WDN = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
/** a day that is over (money is logged after the fact): "yesterday", "on monday", "last friday", "dec 20", "3 days ago" -> { day, rest } */
export function pastDay(src, P, today) {
  let s = ' ' + cut(src, 300) + ' ', day = today; const take = (rx, f) => { const m = rx.exec(s); if (!m) return false; const d = f(m); if (!d) return false; day = d; s = s.slice(0, m.index) + ' ' + s.slice(m.index + m[0].length); return true; };
  take(/\s(?:yesterday|last night)(?: (?:morning|afternoon|evening))?(?=[\s,.])/i, () => P.addDays(today, -1)) || take(/\s(?:today|tonight|just now|this (?:morning|afternoon|evening))(?=[\s,.])/i, () => today)
    || take(/\s(\d{1,2}|two|three|four|five|six) days ago(?=[\s,.])/i, (m) => P.addDays(today, -nOf(m[1])))
    || take(/\s(?:on |last )?(sun|mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?)day(?=[\s,.])/i, (m) => { const k = (P.dow(today) - WDN.indexOf(m[1].slice(0, 3).toLowerCase()) + 7) % 7; return P.addDays(today, -(k || 7)); })
    || take(/\s(?:on )?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?(?=[\s,.])/i, (m) => { const mo = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'].indexOf(m[1].toLowerCase()) + 1, mk = (y) => `${y}-${String(mo).padStart(2, '0')}-${String(m[2]).padStart(2, '0')}`, y = +today.slice(0, 4), a = mk(y); return P.validDay(a) && a <= today ? a : P.validDay(mk(y - 1)) ? mk(y - 1) : ''; });
  return { day, rest: s.replace(/\s+/g, ' ').trim() };
}
const NOTCASH = /\b(?:nq|mnq|es|mes|trades?|trading|points?|stop|target|contracts?|micros?|win|loss|drawdown|pnl|p&l|atlas|zlarior|lit|bots?|room|r)\b/i, FIRM = /\b(?:evals?|evaluation|mffu|payouts?|prop|rapid|builder|accounts?|reset|resets|claude|fees?)\b/i;
const BIZ = /\b(?:business|agency|clients?|domains?|hosting|software|adverti[sz]ing|ads|website|logo|biz)\b/i;
const CAT = /^(?:gas|food|lunch|dinner|breakfast|coffee|groceries|rent|uber|lyft|parking|gym|haircut|clothes|shoes|drinks|snacks|phone|internet|electric|insurance|gift|gifts|movies?|tickets?|car wash|laundry|pharmacy|medicine|books?|games?|subscription|toll|tolls)$/i;
const label = (x) => cap(unq(x).replace(/^(?:on|for|at|to|from|in|of|a|an|the|my|some|it was|was|expense|expenses|spending|spend)(?: (?:on|for|at|of|a|an|the|my|some))* /i, '').replace(/^(?:on|for|at|to|expense|spending)$/i, '').replace(/\s+(?:on|for|at|as|to)$/i, '')).slice(0, 80);
/** the span he asks about -> { from, to, name } */
function span(t, P, today, dflt) {
  const m1 = today.slice(0, 8) + '01', ws = P.weekStart(today);
  if (/\byesterday\b/i.test(t)) return { from: P.addDays(today, -1), to: P.addDays(today, -1), name: 'yesterday' };
  if (/\blast week\b/i.test(t)) return { from: P.addDays(ws, -7), to: P.addDays(ws, -1), name: 'last week' };
  if (/\bthis week\b|\bthe week\b/i.test(t)) return { from: ws, to: today, name: 'this week' };
  if (/\blast month\b/i.test(t)) return { from: P.addMonths(m1, -1), to: P.addDays(m1, -1), name: 'last month' };
  if (/\bthis month\b|\bthe month\b/i.test(t)) return { from: m1, to: today, name: 'this month' };
  if (/\bthis year\b|\bso far this year\b/i.test(t)) return { from: today.slice(0, 4) + '-01-01', to: today, name: 'this year' };
  if (/\btoday\b|\btonight\b/i.test(t)) return { from: today, to: today, name: 'today' };
  return dflt === 'month' ? { from: m1, to: today, name: 'this month' } : dflt === 'week' ? { from: ws, to: today, name: 'this week' } : { from: today, to: today, name: 'today' };
}
const SPANX = '(?: (?:so far )?(?:today|tonight|yesterday|this week|last week|this month|last month|this year|the week|the month)(?: so far)?)';

/* ------------------------------------------------------------------------------------------------ his words -> a draft */
export function readMore(seg, W, P, today) {
  let m; const is = (rx) => (m = rx.exec(seg)), s = seg;

  /* timers and the stopwatch: at once */
  if (/\bstop ?watch\b/i.test(s)) {
    if (/^(?:stop|end|pause|halt)\b/i.test(s)) return { v: 'watch', act: 'stop', now: true }; if (/^(?:reset|clear|cancel|delete)\b/i.test(s)) return { v: 'watch', act: 'reset', now: true };
    if (/^(?:how|what|check|show|read)\b/i.test(s)) return { v: 'watchread', read: true }; if (/^(?:start|begin|run|new|open|resume|continue|set|stop ?watch)\b/i.test(s)) return { v: 'watch', act: 'start', now: true };
    return null;
  }
  if (is(/^(?:how (?:long|much time|much longer|many minutes)(?: is| do i have| have i got)?(?: left| remaining)?(?: (?:on|for|in))?|what(?:'?s| is)(?: left)?(?: on)?|check|show(?: me)?|read|time left(?: on)?|when (?:does|is|will))(?: (?:my|the|all))?(?: (.{2,30}?))? ?timers?\b(?:'s)?.*$/i) && !readDur(s)) return { v: 'tread', read: true, q: unq((m[1] || '').replace(/^(?:my|the|all) /i, '')) };
  if (is(/^(?:(?:what|which|how many|do i have(?: any)?|are there any|any) (?:(?:my|other) )?timers?(?: (?:do i have|are (?:there|running|on|going)|have i got|running|on|going))?(?: (?:on|running|going|right now|now))*|(?:is|are) (?:my|the|any) (.{2,30}? )?timers? (?:still )?(?:running|on|going)(?: still)?)$/i)) return { v: 'tread', read: true, q: unq(m[1] || '') };
  if (/^(?:remind|tell|alert|ping|ring|buzz) me when (?:my |the |that |this )?(?:.{2,30} )?timer (?:ends|is up|is done|goes off|finishes|runs out|rings)$/i.test(s)) return { v: 'tread', read: true, q: '', rings: true };
  if (is(/^(add|take off|take away) (\d+ (?:more )?(?:minutes?|mins?|seconds?|secs?)|a minute|an hour|half an hour|(?:one|two|three|five|ten) (?:more )?minutes?)(?: more)?$/i)) { const d = readDur(m[2].replace(/ more /i, ' ')); if (d) return { v: 'tmod', now: true, act: 'by', by: /^take/i.test(m[1]) ? -d.ms : d.ms, q: '' }; }
  if (is(/^(?:how much time(?: is)? left|how long (?:is )?left|time left)$/i)) return { v: 'tread', read: true, q: '', soft: true };
  if (is(/^(stop|cancel|end|kill|delete|clear|turn off|dismiss|remove|pause|hold|resume|continue|unpause|restart|reset)(?: (all)(?: of)?)?(?: (?:my|the|that|this))?(?: (.{2,30}?))? ?(timers?)$/i)) { const a = m[1].toLowerCase(); return { v: 'tmod', now: true, act: /^(?:pause|hold)$/.test(a) ? 'pause' : /^(?:resume|continue|unpause)$/.test(a) ? 'resume' : /^re(?:start|set)$/.test(a) ? 'restart' : 'stop', all: !!m[2] || /^timers$/i.test(m[4]) && !m[3], q: unq(m[3] || '') }; }
  if (is(/^(add|put|give(?: me)?|take|knock|remove|cut) (.+?) (?:more )?(?:to|on|onto|off|from|off of) (?:my |the |that )?(?:(.{2,30}?) )?timer$/i)) { const d = readDur(m[2]); if (d && !d.rest.replace(/\b(?:another|more|an?)\b/gi, '').trim()) return { v: 'tmod', now: true, act: 'by', by: /^(?:take|knock|remove|cut)/i.test(m[1]) ? -d.ms : d.ms, q: unq(m[3] || '') }; }
  if (is(/^(?:set|start|create|make|give me|run|begin|new|add|put on|put|do|need|i need)?\s*(?:me )?(?:up )?(?:a|an|the|my|another|one)?\s*(.*?)\b(?:timer|count ?down)\b\s*(.*)$/i) && !/\b(?:page|app|focus mode|how|what|why)\b/i.test(s)) {
    const d = readDur(`${m[1]} ${m[2]}`), lab = unq((d ? d.rest : `${m[1]} ${m[2]}`).replace(/\b(?:for|called|named|of|to|from|my|the|a|an|in|please|minutes?)\b/gi, ' ').replace(/^[\s:,-]+/, ''));
    if (d) return { v: 'timer', now: true, ms: d.ms, label: lab }; if (/^(?:set|start|create|make|give me|run|begin|new|put|need|i need)\b|^timer$/i.test(s) && lab.split(' ').length < 4) { const n = /^(\d{1,3})$/.exec(lab); return n ? { v: 'timer', now: true, ms: +n[1] * 60e3, label: '' } : { v: 'timer', now: true, ms: 0, label: lab }; }
  }
  if (is(/^(?:start |set |do |begin |run )?(?:a |an |my )?(?:(.{0,24}?)[- ]?(?:pomodoro|focus (?:session|block|time)|deep work(?: session)?))\b\s*(.*)$/i) && (/^(?:start|set|do|begin|run)\b/i.test(s) || /^(?:a |an )?pomodoro$/i.test(s))) { const d = readDur(`${m[1] || ''} ${m[2]}`), on = unq((d ? d.rest : `${m[1] || ''} ${m[2]}`).trim().replace(/^(?:for|on|to)\s+|\s+(?:for|on)$/gi, '').replace(/^(?:on|for|to) /i, '')); return { v: 'timer', now: true, ms: d ? d.ms : 25 * 60e3, label: on ? 'Focus: ' + on : 'Focus', focus: on || '' }; }
  if (is(/^(?:ring|buzz|beep|ding)(?: me)? (?:in|after) (.+)$/i)) { const d = readDur(m[1]); if (d && !d.rest) return { v: 'timer', now: true, ms: d.ms, label: '' }; }

  /* chance and choices */
  if (/^(?:flip|toss)(?: me)? a coin$|^heads or tails$|^coin flip$/i.test(s)) return { v: 'coin', read: true };
  if (is(/^roll(?: me)?(?: (a|an|one|two|three|four|five|six|\d{1,2}))?(?: (?:d(\d{1,3})|dice|die|six sided dice))$/i)) return { v: 'dice', read: true, n: Math.min(20, m[1] ? nOf(m[1]) : 1), of: m[2] ? Math.max(2, +m[2]) : 6 };
  if (is(/^(?:pick|give me|choose|random)(?: me)?(?: a| any)?(?: random)? number(?: between| from)? (\d{1,7}) (?:and|to|-) (\d{1,7})$/i)) return { v: 'rnd', read: true, a: Math.min(+m[1], +m[2]), b: Math.max(+m[1], +m[2]) };
  if (is(/^(?:pick|choose|decide)(?: (?:for me|one|between|from|one of|one for me))*\s*[:,]?\s+(.+ or .+|.+,.+)$/i)) { const l = m[1].split(/\s*(?:,|\bor\b)\s*(?:or )?/i).map(unq).filter(Boolean); if (l.length > 1 && l.every((x) => x.split(' ').length < 7) && !NOTCASH.test(m[1])) return { v: 'choose', read: true, l }; }

  /* named lists */
  if (is(/^(?:what(?:'?s| is| are| did i have| do i have| else is)?(?: (?:left|still))?(?: on)?|show(?: me)?|read(?: me)?|open|check(?! off| .+ off\b)|how many (?:things|items) (?:are )?(?:left )?on|list) ?(?:my|the|our)? ?(.{2,30}?) list(?: look like)?$/i) && !/^(?:did|do|does|was|were|have|has|can|should|would)\b/i.test(m[1]) && !PLAINLIST.test(m[1].trim()) && !/\b(?:on|my|the)$/i.test(m[1])) return { v: 'lread', read: true, name: m[1] };
  if (is(/^(?:the |my )?(grocery|groceries|shopping|packing) list$/i) || is(/^what (?:do (?:i|we) (?:still )?need|should i get|am i getting) (?:from |at )the (store|supermarket|grocery store)$/i) || is(/^what (?:groceries )?(?:do|should) (?:i|we) (?:need to |have to )?(buy)$/i)) return { v: 'lread', read: true, name: /pack/i.test(m[1]) ? m[1] : 'grocery' };
  if (is(/^(?:what|which|show(?: me)?|how many)(?: all)?(?: of)?(?: my)? lists(?: do i have| have i got)?$/i)) return { v: 'lread', read: true, name: '', all: true };
  if (is(/^(?:check|tick|cross) (?:off )?(?:everything|all(?: of (?:it|them))?)(?: off)? (?:on|from|off) (?:my |the |our )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[1])) return { v: 'lall', name: m[1] };
  if (is(/^(?:put|add) (.+?) back (?:on|onto|to|in) (?:my |the |our )?(?:(.{2,30}?) )?list$/i) && !PLAINLIST.test(m[2] || 'x')) { const l = splitItems(m[1]); if (m[2] || isFood(l)) return { v: 'ladd', name: m[2] || 'grocery', items: l }; }
  if (is(/^(?:clear|empty|wipe|reset)(?: out)? (?:my |the |our )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[1])) return { v: 'lclear', name: m[1] };
  if (is(/^(?:clear|remove|delete) (?:the )?(?:done|checked|finished|crossed)(?: off)?(?: ones| items| things)? (?:from|on|off) (?:my |the )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[1])) return { v: 'lclear', name: m[1], done: true };
  if (is(/^(?:delete|remove|scrap|get rid of) (?:my |the )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[1])) return { v: 'ldel', name: m[1] };
  if (is(/^(?:take|remove|delete|cross|scratch|drop) (?:off )?(.+?) (?:off(?: of)?|from) (?:my |the |our )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[2])) return { v: /^(?:cross|scratch)/i.test(s) ? 'ltick' : 'loff', name: m[2], items: splitItems(m[1]) };
  if (is(/^(?:check|tick|cross|mark)(?: off)? (.+?)(?: off| as done| done)? (?:on|from|off|in) (?:my |the |our )?(.{2,30}?) list(?: as done| done)?$/i) && !PLAINLIST.test(m[2])) return { v: 'ltick', name: m[2], items: splitItems(m[1]) };
  if (is(/^(?:make|start|create|write|begin|new)(?: me)? (?:a |an |my )?(?:new )?(?:to-?do|task|to do)s?(?: list)?(?: for)?(?: (today|tomorrow|(?:next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day))?\s*(?:[:,-]|with|of)\s*(.+)$/i)) { const l = splitItems(m[2]), w = m[1] ? W(m[1]) : null; if (l.length) return { v: 'madd', items: l, day: w && w.day ? w.day : '' }; }
  if (is(/^(?:make|start|create|begin|new|add)(?: me)? (?:a |an |my )?(?:new )?(?:list (?:called|named|for|of) (.{2,30}?)|(.{2,30}?) list)\s*(?:[:,-]|with|of|that has)\s*(.+)$/i) && !PLAINLIST.test(m[1] || m[2])) return { v: 'ladd', name: m[1] || m[2], items: splitItems(m[3]), fresh: true };
  if (is(/^(?:make|start|create|begin|new)(?: me)? (?:a |an |my )?(?:new )?(?:list (?:called|named|for|of) (.{2,30}?)|(.{2,30}?) list)$/i) && !PLAINLIST.test(m[1] || m[2])) return { v: 'ladd', name: m[1] || m[2], items: [], fresh: true };
  if (is(/^(?:add|put|throw|get|stick) (.+?) (?:to|on|onto|in|into) (?:my |the |our )?(.{2,30}?) list$/i) && !PLAINLIST.test(m[2].trim())) return { v: 'ladd', name: m[2], items: splitItems(m[1]) };
  if (is(/^(?:add|put) (?:to|on) (?:my |the |our )?(.{2,30}?) list\s*[:,-]?\s*(.+)$/i) && !PLAINLIST.test(m[1])) return { v: 'ladd', name: m[1], items: splitItems(m[2]) };
  if (is(/^(?:add|put) (.+?) (?:to|on|onto) (my|the) list$/i)) {
    const l = splitItems(m[1]); if (isFood(l)) return { v: 'ladd', name: 'grocery', items: l };
    if (l.length > 1 && l.every((x) => x.split(' ').length <= 5 && !W(x).any && !/^(?:task|event|bill|shift|note|reminder)\b/i.test(x))) return { v: 'madd', items: l };
  }
  if (is(/^(?:(?:we|i)(?:'re|'m| are| am)? (?:all )?(?:need|out of|running low on|low on)|buy|get|pick up|grab)(?: some| more)? (.+?)(?: (?:from|at) the (?:store|supermarket))?$/i)) { const l = splitItems(m[1]); if (isFood(l)) return { v: 'ladd', name: 'grocery', items: l }; }
  if (is(/^(?:i |we )?(?:just )?(?:got|bought|picked up|grabbed) (?:the |some )?(.+)$/i)) { const l = splitItems(m[1]); if (isFood(l) && !/\d/.test(m[1])) return { v: 'ltick', name: '', items: l, soft: true }; }

  /* his own money: typed by him, on this phone */
  if (!NOTCASH.test(s)) {
    if (is(new RegExp(`^(?:how much (?:did|have|do|am) (?:i|we)(?:'ve)? (?:spend|spent|spending)|what (?:did|have) (?:i|we) (?:spend|spent)|what(?:'?s| is) my (?:spending|total spending)|show(?: me)? (?:my |what i )(?:spending|expenses|spent)|(?:my |list my |read my )(?:spending|expenses)|where (?:did|does|is) (?:all )?my money (?:go|going|gone))(?: (?:on|for|at) (.+?))??${SPANX}?$`, 'i')) && !FIRM.test(m[1] || '')) return { v: 'mread', read: true, kind: 'spend', q: unq(m[1] || '').replace(/^(?:the|my|it) ?/i, ''), sp: span(s, P, today, 'month') };
    if (is(new RegExp(`^(?:what(?:'?s| is| was) my (?:income|biggest expense|side income)|how much income(?: (?:did|have) i (?:log|logged|have|make))?|show(?: me)? my income|my income|biggest expense|what was my biggest expense)${SPANX}?$`, 'i'))) return { v: 'mread', read: true, kind: /biggest/i.test(s) ? 'big' : 'income', q: '', sp: span(s, P, today, 'month') };
    if (is(/^(?:how much (?:have|did) i saved?|how(?:'?s| is| are)? my savings?|how(?:'?s| is) (?:my |the )?(.{2,30}?) (?:fund|savings(?: goal)?)|how close am i to (?:my |the )?(.{2,30}?) (?:fund|savings goal))(?: (?:for|toward|towards) (?:my |the |a )?(.{2,30}))?(?: (?:doing|going|coming along|looking))?$/i)) return { v: 'mread', read: true, kind: 'goal', q: unq(m[1] || m[2] || m[3] || ''), sp: span('', P, today), soft: true };
    if (is(new RegExp(`^(?:add|put|move|save|set aside|log|stash) ${AMB} (?:more )?(?:to|toward|towards|in|into|for|on) (?:my |the )?(.{2,30}?) (?:fund|savings goal|savings|goal|stash)$`, 'i')) || is(new RegExp(`^(?:i )?saved ${AMB} (?:to|toward|towards|for) (?:my |the |a )?(.{2,30}?)(?: fund| goal)?$`, 'i'))) return { v: 'gput', usd: money(m[1], m[2]), q: unq(m[3]) };
    if (is(new RegExp(`^(?:(?:add|put|set aside|stash|log) ${AM} (?:more )?(?:to|toward|towards|in|into) (?:my |the )?savings|(?:i |we )?(?:just )?saved ${AM}(?: today| this week)?)$`, 'i'))) return { v: 'gput', usd: money(m[1] || m[3] || m[5] || m[7], m[2] || m[4] || m[6] || m[8]), q: '' };
    if (is(new RegExp(`^(?:(?:add|make|create|start|set|new)(?: me)?(?: up)? )?(?:a |an |my )?(?:new )?savings goal(?: (?:of|for|called))?\\s*[:,-]?\\s*(.+)$`, 'i')) || is(new RegExp(`^(?:i (?:want|need|'d like) to )?save (?:up )?${AM} (?:for|to buy) (?:my |the |a |an )?(.{2,40})$`, 'i'))) {
      if (m.length > 3) return { v: 'gnew', usd: money(m[1] || m[3], m[2] || m[4]), label: cap(unq(m[5])) };
      const a = new RegExp(AMB, 'i').exec(m[1]); if (a) return { v: 'gnew', usd: money(a[1], a[2]), label: label(m[1].replace(a[0], ' ').replace(/\b(?:by|of|worth)\b/gi, ' ')) }; return { v: 'gnew', usd: 0, label: label(m[1]) };
    }
    if (is(/^(?:delete|remove|cancel|scrap) (?:my |the |that )?(last|latest|.{2,40}?) (expense|spending|purchase|income|charge)(?: (?:entry|line))?(?: (.+))?$/i)) return { v: 'mdel', kind: /income/i.test(m[2]) ? 'income' : 'spend', q: /^(?:last|latest)$/i.test(m[1]) ? '' : unq(m[1]) };
    if (is(new RegExp(`^(?:change|fix|correct|make|update) (?:my |the |that )?(last|latest|.{2,40}?) (?:expense|spending|purchase|charge) (?:to|was|is) ${AMB}$`, 'i'))) return { v: 'mfix', q: /^(?:last|latest)$/i.test(m[1]) ? '' : unq(m[1]), usd: money(m[2], m[3]) };
    const inc = /\b(?:income|paycheck|pay ?check|tips)\b/i.test(s) && !/\b(?:tax|goal)\b/i.test(s) || /^(?:i |we |just |i just )*(?:got paid|received|earned|was paid|made)\b/i.test(s) && !/^(?:i |we |just )*made\b(?!.*\bfrom\b)/i.test(s) || /^(?:i |just )*(?!sam owes)(?:\w+) paid me\b/i.test(s) || /^(?:i |we |just )*got\b.*\bfrom (?!the store|the shop|target|walmart|amazon)/i.test(s) && !/\bfor\b/i.test(s);
    const isLog = /^(?:log|record|track|enter|add|put|spent|paid|bought|got|received|earned|made|(?:i|we)(?:'ve| have)? (?:just )?(?:spent|paid|bought|got|received|earned|made|was paid)|just (?:spent|paid|bought|got)|new|expense|income|spend|\w+ paid me)\b/i.test(s) || /^\$ ?\d/.test(s) && !/\b(?:website|site|payout|goal|budget|left|short|off|deposit)\b/i.test(s) || CAT.test(s.split(/\s+\$?\d/)[0]);
    const a = new RegExp(AM, 'i').exec(s) || (/^(?:(?:i|we|just|have|'ve) )*(?:log|record|track|spent|spend|bought|expense|income|add (?:an? )?(?:expense|income)|new expense)\b/i.test(s) ? new RegExp(`(?:^|\\s)${AMB}(?=\\s|$)(?! ?(?:minutes?|mins?|hours?|hrs?|pages?|reps?|miles?|steps?|pounds?|lbs?|calories|days?|weeks?|times?|people|am|pm|%|percent))`, 'i').exec(s) : null);
    if (a && isLog && !/\b(?:remind|note|remember|bill|goal|if|should|budget|owe|owes)\b/i.test(s) && !/^(?:add|put) .*\b(?:to|on|in) (?:my |the )?(?:list|planner|calendar|journal|notes?)\b/i.test(s) && !/\b(?:a|per|every|each) (?:month|week|year)\b|\bmonthly\b/i.test(s)) {
      const usd = a.length > 4 ? money(a[1] || a[3], a[2] || a[4]) : money(a[1], a[2]); if (!usd) return null;
      if (FIRM.test(s)) return /^(?:i |we |just )*(?:log|record|track|spent|add|paid|bought|got)\b/i.test(s) ? { v: 'mfirm', read: true } : null;
      const raw = (s.slice(0, a.index) + ' ' + s.slice(a.index + a[0].length)), pd = pastDay(raw.replace(/\s+/g, ' '), P, today), verb = /^(?:(?:i|we|just|have|'ve|i've) )*(?:log|record|track|enter|add|put|spent|spend|paid|bought|got paid|got|received|earned|made|was paid|new)?\s*(?:an? |some )?(?:business |personal )?(?:expense|purchase|income|spending)?\s*(?:of |for |on |at |from |:|,|-)*/i;
      let what = pd.rest.replace(verb, '').replace(/\b(?:in |of |as )?(?:income|expense|expenses|spending)\b/gi, ' ').replace(/\s+/g, ' ').trim(); what = label(what.replace(/\b(?:for|on) (?:the |my )?(?:business|agency)$/i, '').replace(/ (?:in|on|to|into) (?:my|the)(?: money(?: page)?)?$/i, ''));
      if (inc) return { v: 'earn', usd, day: pd.day, label: label(pd.rest.replace(verb, '').replace(/\b(?:in |of |as )?(?:income)\b/gi, ' ').replace(/\s+/g, ' ')) || 'Income', src: /\b(?:work|job|paycheck|pay ?check|shift|tips|boss)\b/i.test(s) ? 'job' : /\b(?:client|website|site|agency|care plan|customer)\b/i.test(s) ? 'mercury' : 'other' };
      if (/^(?:add|put|new|\$)/i.test(s) && !/\b(?:expense|spending|purchase)\b/i.test(s) && !/\b(?:on|for|at)\b/i.test(raw) && !CAT.test(what)) return null;
      if (/^(?:i |we |just )*(?:got|made)\b/i.test(s)) return null;
      return { v: 'spend', usd, day: pd.day, label: what, scope: BIZ.test(s) ? 'business' : 'personal' };
    }
  }

  /* habits */
  if (is(/^(?:add|new|start|create|make|track)(?: me)? (?:a |an |my )?(?:new )?(?:(?:daily|weekly) )?habit\s*(?:[:,-]|of|to|called|for)?\s*(.+)$/i) || is(/^(?:add|track) (.+?) (?:as a|to my) habits?(.*)$/i)) {
    let t = m[1] + (m[2] || ''), n = 0; const w = /\s*,?\s*(\d|once|twice|three|four|five|six)(?: ?x| times)?(?: times)? (?:a|per|each|every) week\b/i.exec(t); if (w) { n = /once/i.test(w[1]) ? 1 : /twice/i.test(w[1]) ? 2 : nOf(w[1]); t = t.replace(w[0], ''); }
    return { v: 'hadd', name: cap(unq(t.replace(/\s*,?\s*\b(?:every ?day|daily|each day)\b/i, ''))), n };
  }
  if (/^(?:what|which) notes (?:do i have|did i (?:write|take|make))(?: today)?$/i.test(s)) return readMore('read my notes', W, P, today);
  if (/^(?:did i (?:do|finish|hit) (?:all )?my habits?(?: today)?|(?:my |all my |show (?:me )?my |what are my )?habit streaks?|how are my habits(?: going| looking| doing)?)$/i.test(s)) return { v: 'hread', read: true, q: '' };
  if (is(/^(?:what|which|any|show(?: me)?|how (?:are|many))?\s*(?:of )?(?:my )?habits?(?: (?:are |do i have |have i )?(?:left|due|doing|going|open|today|still to do|done|to do))*(?: (?:for )?today| this week)?$/i) && !/^habit$/i.test(s)) return { v: 'hread', read: true, q: '' };
  if (is(/^(?:what(?:'?s| is)|how(?:'?s| is| long is)|show(?: me)?)?\s*(?:my |the )?(.{2,30}?) (?:streak|habit)(?: (?:at|now|going|looking))?$/i) && !/^(?:delete|remove|stop|drop|mark|check|log|did|i|finish|win|winning|losing|bot|new|add|start)\b/i.test(m[1]) && !NOTCASH.test(m[1])) return { v: 'hread', read: true, q: unq(m[1]), soft: true };
  if (is(/^stop tracking (?:my |the )?(.+)$/i) && !NOTCASH.test(m[1])) return { v: 'hdel', q: unq(m[1].replace(/ habit$/i, '')) };
  if (is(/^(?:delete|remove|drop|stop tracking|quit) (?:my |the )?(.+?) habit$/i)) return { v: 'hdel', q: unq(m[1]) };
  if (is(/^(?:log|mark|check off|tick|did|i did|finish|complete|done with)(?: off)? (?:my |the )?(.+?) habit(?: (?:as )?done)?(?: (?:for )?today)?$/i)) return { v: 'hdone', q: unq(m[1]) };

  /* the Planner, finer */
  if (is(/^(?:rename|retitle) (?:my |the )?(.+?) (?:to|as) (.+)$/i) || is(/^change (?:the )?(?:name|title) of (?:my |the )?(.+?) to (.+)$/i) || is(/^call (?:my |the )?(.+?) "(.+?)" instead$/i)) return { v: 'ren', src: W(m[1]), title: cap(unq(m[2])) };
  if (is(/^(?:make|mark|set|flag) (?:my |the )?(.+?) (?:as |to )?(?:a |my )?(high|top|medium|low|no|normal|p[123])?(?: |-)?(?:priority|important|urgent|p([123]))$/i) && !/^(?:it )?(?:a|the)$/i.test(m[1])) { const w = (m[2] || '').toLowerCase(), p = m[3] ? +m[3] : /^p/.test(w) ? +w[1] : w === 'medium' ? 2 : w === 'low' ? 3 : w === 'no' || w === 'normal' ? 0 : 1; return { v: 'prio', src: W(m[1].replace(/\s+(?:as|to|a|my)$/i, '')), p }; }
  if (is(/^(?:my |the )?(.{2,60}?) (?:takes|will take|is going to take|should take)(?: about| around)? (.+)$/i) && !/^(?:it|this|that|what|how|who|lit|atlas)\b/i.test(m[1])) { const d = readDur(m[2]); if (d && !d.rest && d.ms >= 60e3) return { v: 'est', src: W(m[1]), min: Math.round(d.ms / 60e3), soft: true }; }
  if (is(/^(?:add|put|attach)(?: a)? note (?:to|on) (?!self\b|myself\b|my (?:journal|planner|notes?)\b)(?:my |the )?(.+?)\s*(?::|,? saying|,? that says)\s*(.+)$/i)) return { v: 'inote', src: W(m[1].replace(/ (?:task|event)$/i, '')), text: unq(m[2]) };
  if (is(/^add (?:a |the )?(?:sub-?task|step|sub-?tasks|steps)\s*(?:to|for|on|under) (?:my |the )?(.+?)\s*[:,]\s*(.+)$/i)) return { v: 'step', src: W(m[1]), items: splitItems(m[2]) };
  if (is(/^add (?:a |the )?(?:sub-?task|step)s?\s*[:,]?\s*(.+?) (?:to|under|on) (?:my |the )?(.+)$/i)) return { v: 'step', src: W(m[2]), items: splitItems(m[1]) };
  if (is(/^(?:reopen|un-?check|un-?tick|un-?finish|un-?do) (?:my |the )?(.{3,}?)(?: task)?$/i) && !/^(?:it|that|this|last|everything|what|my last)\b/i.test(m[1]) && !/^undo\b/i.test(s) || is(/^(?:mark |my |the )?(.+?) (?:is not|isn't|as not|not|wasn't) (?:actually )?(?:done|finished)(?: yet)?$/i)) return { v: 'reopen', q: unq(m[1].replace(/^mark (?:my |the )?/i, '')) };
  if (is(/^(?:put|move|push|send|leave) (?:my |the )?(.+?) (?:to|in|into|on|for|under) (?:my |the )?(?:someday|back burner|later|someday list|some day)(?: list)?$/i)) return { v: 'some', src: W(m[1]) };
  if (is(/^(?:swap|switch|trade)(?: the times? of)? (?:my |the )?(.+?) (?:and|with|for) (?:my |the )?(.+)$/i) && !NOTCASH.test(m[1] + ' ' + m[2])) return { v: 'swap2', a: W(m[1]), b: W(m[2]) };
  if (is(/^(?:copy|duplicate) (?:my |the )?(.+?) (?:to|for|on|onto) (.+)$/i)) { const w = W(m[2]); if (w.day && !w.rest) return { v: 'dup', src: W(m[1]), w }; }
  if (is(/^(?:clear|wipe|free up|cancel everything|delete everything|cancel all(?: my)? (?:events|plans|meetings))(?: (?:on|for))?(?: my| the)?(?: (?:whole|entire))?\s*(.*)$/i)) { const t = m[1].replace(/^(morning|afternoon|evening|night|day|schedule|calendar)\b/i, (x) => ({ day: 'today', schedule: 'today', calendar: 'today' }[x.toLowerCase()] || 'this ' + x)).replace(/\b(today) (?=\S)/i, (x, y, k, all) => (/\b(?:tomorrow|day|on)\b/i.test(all.slice(k + 5)) ? '' : x)).replace(/\bfor\b/i, ''), w = W(/^this night/.test(t) ? t.replace('this night', 'tonight') : t); if (w.day && !w.rest && !w.bad) return { v: 'wipe', w }; }

  /* waiting on, wins, top three, focus done */
  if (is(/^(?:who|what)(?: else)? am i (?:still )?waiting (?:on|for)$/i) || is(/^(?:show(?: me)? )?(?:my )?waiting(?: list| on list|-on list)$/i)) return { v: 'wread', read: true };
  if (is(/^(?:i(?:'m| am) )?(?:still )?waiting (?:on|for) (.{2,60}?)(?:\s+(?:for|about|to send|to)\s+(.+)|\s*:\s*(.+))?$/i)) { const w = W(m[2] || m[3] || ''); return { v: 'wadd', who: cap(unq(m[1])), text: cap(unq(m[2] || m[3] || m[1])), due: w.day || '' }; }
  if (is(/^(?:i(?:'m| am) )?(?:not waiting (?:on|for)|no longer waiting (?:on|for)|done waiting (?:on|for)) (.{2,60}?)(?: anymore| any more| now)?$/i) || is(/^(.{2,40}?) (?:got back to me|finally answered|replied)$/i)) return { v: 'wdone', q: unq(m[1]), soft: / (?:got back|finally|replied)/i.test(s) };
  if (is(/^(?:log|add|record|save)(?: this as)? (?:a |my )?(?:big |small )?win\s*[:,-]?\s*(?:that )?(.+)$/i) || is(/^(?:big |small )?win\s*[:]\s*(.+)$/i)) return NOTCASH.test(m[1]) && /\$|\bpoints?\b|\bcontracts?\b/i.test(m[1]) ? null : { v: 'win', text: cap(unq(m[1])) };
  if (is(new RegExp(`^(?:what (?:are|were) my|show(?: me)? my|list my|my) wins${SPANX}?$`, 'i'))) return { v: 'winread', read: true, sp: span(s, P, today, 'week') };
  if (is(/^(?:set |make )?(?:my )?(?:top (?:three|3|two|2)|three priorities|big three)(?: (?:things|priorities|tasks))?(?: (?:for )?(today|tomorrow))?(?: (?:are|is|to|to be)|\s*[:,-])?\s+(.+)$/i) && !/^(?:for )?(?:today|tomorrow|are|is)$/i.test(m[2])) { const l = splitItems(m[2]); if (l.length > 1) return { v: 'top3', day: /tomorrow/i.test(m[1] || '') ? P.addDays(today, 1) : today, items: l.slice(0, 3) }; }
  if (is(/^(?:what (?:are|is) |show(?: me)? )?my (?:top (?:three|3)|three priorities|big three)(?: (?:things|priorities|tasks))?(?: (?:for )?(today|tomorrow))?$/i)) return { v: 'topread', read: true, day: /tomorrow/i.test(m[1] || '') ? P.addDays(today, 1) : today };
  if (is(/^(?:log|record|add) (.+?) of (?:focus|deep work|work|studying|study|reading)(?: (?:time|on|for))*\s*(.*)$/i) || is(/^(?:i )?(?:just )?(?:worked|focused|studied) (?:on )?(.+)$/i)) { const all = m[2] != null ? `${m[1]} on ${m[2]}` : m[1], d = readDur(all); if (d && d.ms >= 60e3 && d.ms <= 12 * 3600e3) { const pd = pastDay(d.rest, P, today); return { v: 'focus', min: Math.round(d.ms / 60e3), title: cap(unq(pd.rest.replace(/^(?:on|for)\s+|\s+(?:for|on)$/gi, '').replace(/^(?:on|for) /i, ''))) || 'Focus', day: pd.day }; } }
  if (is(new RegExp(`^how (?:much|long|many (?:hours|minutes)(?: of)?)(?: (?:focus|deep work|focus time))?(?: (?:did|have) i)? ?(?:focus|focused|do|done|work|worked)?${SPANX}?$`, 'i')) && /\bfocus|deep work\b/i.test(s)) return { v: 'fread', read: true };

  /* look something up in his own plan */
  if (is(/^(?:am i (?:free|busy|open|available)|do i have (?:time|anything|something|plans)(?: on| planned| scheduled)?|is (?:there )?anything (?:on|planned|scheduled))(?: (?:for|to) (.+?))?(?:\s+((?:at|on|tomorrow|today|tonight|this|next|mon|tue|wed|thu|fri|sat|sun|after|from|between|in)\b.*))?$/i)) { const w = W((m[2] || m[1] || 'today').replace(/^for /i, '')); if (w.any && !w.rest && !w.rec) return { v: 'free', read: true, w }; if (!m[1] && !m[2]) return { v: 'free', read: true, w: W('today') }; }
  if (is(/^(?:when(?:'?s| am i| is my| do i have| will i be)?(?: my| the)? (?:next )?free(?: time| hour| slot)?|(?:what(?:'?s| is)|show(?: me)?) my (?:next )?free (?:time|hour|slot)s?|how much (?:free )?time do i have(?: left)?)\s*(.*)$/i)) { const w = W(m[1] || 'today'); if (!w.rest && !w.t) return { v: 'gaps', read: true, day: w.day || today }; }
  if (is(new RegExp(`^(?:what (?:did|have) i (?:get|gotten|got|finish|finished|do|done|accomplish|accomplished|complete|completed)(?: done| accomplished)?|what(?:'?s| is| was) done)${SPANX}?$`, 'i'))) return { v: 'didread', read: true, sp: span(s, P, today), soft: true };
  if (is(/^(?:what(?:'?s| is)|anything|show(?: me)?(?: what'?s)?|what tasks are|which tasks are) (?:over ?due|late)$|^what am i behind on$/i)) return { v: 'late', read: true };
  /* his Personal page (no passcode on it): a pinned note, the next bill, what comes out on a day */
  if (is(/^what did i (?:pin|write|save|note|put)(?: down)? (?:about|on|for) (?:my |the )?(.{2,40})$/i)) return { v: 'pinq', read: true, q: unq(m[1]), soft: true };
  if (is(/^what(?:'?s| is) my (\w+(?: \w+){1,3})$/i) && !NOTCASH.test(m[1]) && !FIRM.test(m[1])) return { v: 'pinq', read: true, q: unq(m[1]), soft: true, all: true };
  if (/^(?:(?:what|which) bill (?:is|comes|do i have) next|what(?:'?s| is) (?:my|the) next bill|(?:my )?next bill|when is my next bill)(?: due)?$/i.test(s)) return { v: 'billq', read: true, day: '', soft: true };
  if (is(/^what(?:'?s| is|s)? (?:coming|going) out(?: of my (?:bank )?account)? (?:on )?(.+)$/i) || is(/^(?:what|which|any) bills? (?:is|are|do i have) (?:due )?(?:on )?(.+)$/i)) { const w = W(m[1]); if (w.day && !w.rest) return { v: 'billq', read: true, day: w.day, soft: true }; }
  if (is(/^what (?:am i (?:supposed to (?:do|be doing)|doing)|do i have(?: (?:to do|going on|planned|on))?|do i (?:gotta|got to|need to|have to) do)(?: on| for)? (tomorrow|(?:next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|before (?:i (?:go to )?(?:sleep|bed)|bed))$/i)) { const w = /^before/i.test(m[1]) ? { day: today } : W(m[1]); if (w.day) return { v: 'dayq', read: true, day: w.day, soft: true }; }
  if (is(/^what(?:'?s| is| do i have)(?: (?:on|happening|going on|planned))? at (\d{1,2}(?::\d\d)?(?: ?[ap]m)?|noon)(?: (?:on )?(.+))?$/i)) { const w = W(`at ${m[1]} ${m[2] || 'today'}`); if (w.any && !w.rest) return { v: 'atq', read: true, w, soft: true }; }
  if (is(/^(?:did i|have i) (?:already )?(?:finish(?:ed)?|done?|complete[d]?|check(?:ed)? off) (?:my |the )?(.{2,60}?)(?: yet| already)?$/i) && !/\b(?:habits?|today|this week)\b/i.test(m[1])) return { v: 'didq', read: true, q: unq(m[1]), soft: true };
  if (is(/^(?:when(?:'?s| is| are| do i have)|what (?:time|day) (?:is|do i have)|how (?:long|many days|much longer) (?:until|till|til|before|to)|where is) (?:my |the )?(?:next )?(.{2,40}?)(?: again| on my (?:planner|calendar))?$/i)) return { v: 'when', read: true, q: unq(m[1]), left: /^how/i.test(s), soft: true };
  if (is(/^(?:read(?: me)?|show(?: me)?|what(?:'?s| is)(?: in)?|open) (?:my |today'?s |yesterday'?s )?(?:(today|yesterday)'?s )?(notes?|journal|diary)(?: (?:for |from )?(today|yesterday))?$/i) || is(/^what did i (?:write|journal|note)(?: down)?()()(?: (today|yesterday))?$/i)) return { v: 'nread', read: true, day: /yesterday/i.test(s) ? P.addDays(today, -1) : today, journal: /journal|diary/i.test(s) };
  if (is(/^snooze(?: (?:it|that|this|the reminder|my reminder|the alarm|(?:my |the )?(.+?)(?: reminder)?))?(?: (?:for|by|until|till|to))? ?((?:for |until |till |to )?(?:\d|an?\b|half|five|ten|fifteen|twenty|thirty|tomorrow|tonight|noon).*)?$/i)) { const d = readDur((m[2] || '').replace(/^(?:for|until|till|to) /i, '')); return { v: 'snooze', q: unq(m[1] || ''), ms: d && !d.rest ? d.ms : m[2] ? 0 : 10 * 60e3, w: W((m[2] || '').replace(/^for /i, '')) }; }
  if (is(/^(?:call|phone|ring|dial|facetime) (?:my |the )?(\+?[\d() -]{7,}|[a-z][\w' -]{1,30}?)(?: (?:now|for me))?$/i) && !/\b(?:back|it|me|day|tomorrow|today|at|on|in|a|about)\b/i.test(m[1]) && !/^(?:script|sheet|list|page)/i.test(m[1]) && !/\b(?:is|as|done|finished)\b/i.test(m[1])) return { v: 'dial', read: true, q: unq(m[1]), soft: true };
  return null;
}
/** the words a chained ask may start its next step with (act.js splitSteps) */
export const MORE_VERB = "set (?:a|an|the|my)|start (?:a|an|the|my)|stop the|pause the|resume the|rename|swap|snooze|clear my|flip a|roll|spent|i spent|paid|bought|check|tick|cross|save \\$?\\d|make|copy|duplicate|reopen|what(?:'?s| is) (?:on )?my|how much did i spend|show me my|read (?:me )?my|call the|add";

/* ------------------------------------------------------------------------------------------------ a draft -> the exact change, or the answer */
export function createMore(h) {
  const { Stop, Ask, picked, find, missing, guard, when, evWhen, tkWhen, msWhen, shiftsFrom, wall, nowMs, usd, uid, LINK, tokens, fuzzyEq, clone } = h;
  const rand = typeof h.rand === 'function' ? h.rand : Math.random, day0 = (S, d) => S.P.dayWordLc(d, S.today);
  const MLINK = { href: LINK.planner.href.replace(/planner\.html$/, 'money.html'), label: 'Money' };
  const score = (q, title) => { const st = (x) => (x.length > 5 && /ing$/.test(x) ? x.slice(0, -3).replace(/([bdgmnprt])\1$/, '$1') : x), a = tokens(q).map(st), b = tokens(title).map(st); if (!a.length || !b.length) return 0; const n = a.filter((x) => b.some((y) => x === y || fuzzyEq(x, y) || (x.length > 3 && fuzzyEq(y, x)))).length; return n / a.length + (n === b.length && n === a.length ? 0.5 : 0); };
  const best = (q, l, text, least) => l.map((x) => ({ x, s: score(q, text(x)) })).filter((x) => x.s >= (least || 0.6)).sort((a, b) => b.s - a.s);

  /* named lists: a Planner task with a checklist */
  const listTasks = (S) => S.tasks.filter((t) => !t.done && t.checklist.length && (/ list$/i.test(t.text) || /^groceries$/i.test(t.text)) || !t.done && (/ list$/i.test(t.text) && t.text.split(' ').length <= 6 || /^groceries$/i.test(t.text)));
  const listOf = (S, raw) => { const k = listName(raw), l = listTasks(S), key = (t) => listName(t.text).key; return l.find((t) => key(t) === k.key) || (k.key !== 'groceries' && (best(k.key, l, (t) => t.text.replace(/ list$/i, ''), 0.99)[0] || {}).x) || null; };
  const openItems = (t) => t.checklist.filter((c) => !c.done);
  const said = (t) => /^groceries$/i.test(t) ? 'your grocery list' : 'your ' + t.toLowerCase();
  const setList = (S, t, nx, say, title, rep) => ({ k: 'swap', path: 'task:' + t.id, was: t, item: S.P.normTask(nx), ref: { k: 'task', id: t.id }, say, title: title || t.text, rep: (S2) => { const x = S2.tasks.find((y) => y.id === t.id); used(x); return x ? rep(x) : ''; } });
  const leftText = (x) => { const n = openItems(x).length; return n ? `${n} left: ${openItems(x).slice(0, 8).map((c) => c.text).join(', ')}${n > 8 ? '…' : ''}` : 'nothing left on it'; };
  /** "milk" crossed off, wherever it stands on a list */
  function tick(S, q, name, off) {
    const L = name ? [listOf(S, name)].filter(Boolean) : listTasks(S), hits = [], no = [];
    for (const it of arr(q)) { let f = null; for (const t of L) { const c = best(it, t.checklist.filter((x) => off || !x.done), (x) => x.text, 0.99)[0]; if (c && (!f || c.s > f.s)) f = { t, c: c.x, s: c.s }; } if (f) hits.push(f); else no.push(it); }
    return { hits, no, L };
  }
  function tickOp(S, d) {
    const off = d.v === 'loff', R = tick(S, d.items, d.name, off); if (!R.hits.length) { if (d.soft) throw new Stop('', { soft: true }); throw new Stop(R.L.length || !d.name ? `I cannot find ${andList(d.items.map((x) => `"${x}"`))} on ${d.name ? said(listName(d.name).title) : 'your lists'}. Nothing was changed.` : `You have no ${listName(d.name).title.toLowerCase()} yet. Nothing was changed.`, { missing: true }); }
    const t = R.hits[0].t, ids = new Set(R.hits.filter((x) => x.t === t).map((x) => x.c.id)), names = R.hits.filter((x) => x.t === t).map((x) => x.c.text), nx = clone(t);
    nx.checklist = off ? nx.checklist.filter((c) => !ids.has(c.id)) : nx.checklist.map((c) => (ids.has(c.id) ? { ...c, done: true } : c));
    return setList(S, t, nx, `${off ? 'Take' : 'Check'} ${andList(names)} off ${said(t.text)}${R.no.length ? ` (not on it: ${R.no.join(', ')})` : ''}`, names.join(', '), (x) => `${cap(andList(names))} ${off ? 'removed' : 'checked off'}. ${t.text}: ${leftText(x)}`);
  }

  /* money */
  const rows = (S, k) => arr(S.mon && S.mon[k]).filter((r) => r && typeof r === 'object' && r.usd != null && /^20\d\d-/.test(r.date || ''));
  const moneyOk = (S) => { if (S.bad.money) throw new Stop('Your saved Money entries could not be read, so I will not write over them. Nothing was changed.', { links: [MLINK] }); };
  const sum = (l) => Math.round(l.reduce((a, r) => a + (+r.usd || 0), 0) * 100) / 100;
  const within = (l, sp) => l.filter((r) => r.date >= sp.from && r.date <= sp.to);
  const newest = (l) => l.slice().sort((a, b) => b.date.localeCompare(a.date) || l.indexOf(b) - l.indexOf(a));
  function goalHit(S, q, soft) { const l = arr(S.mon && S.mon.goals).filter((g) => g && g.id && g.label && g.target); if (!q && l.length === 1) return l[0]; const b = q ? best(q, l, (g) => g.label, 0.6)[0] : null; if (b) return b.x; if (soft) return null; throw new Stop(l.length ? `Which savings goal? You have ${andList(l.map((g) => `"${g.label}"`))}. Nothing was changed.` : 'You have no savings goal yet. Say "savings goal car 5000" first. Nothing was changed.', { links: [MLINK] }); }

  /* habits */
  const habits = (S) => S.st.habits.filter((x) => !x.archived);
  function habitHit(S, q, soft) { const b = best(q, habits(S), (x) => x.name, 0.6); if (b.length > 1 && b[1].s >= b[0].s - 0.01) throw new Stop(`Which one: ${andList(b.slice(0, 3).map((x) => `"${x.x.name}"`))}? Nothing was changed.`); if (b.length) return b[0].x; if (soft) return null; throw new Stop(`I cannot find a habit "${q}". ${habits(S).length ? `You have ${andList(habits(S).map((x) => x.name))}.` : 'You have no habits yet: say "add a habit: read 10 pages".'} Nothing was changed.`, { missing: true }); }
  function habitDone(S, x) {
    const cur = S.st.habitLog[S.today] || {}; if (cur[x.id]) throw new Stop(`"${x.name}" is already checked off today. Nothing was changed.`);
    return { k: 'set', path: 'hlog:' + S.today, was: S.st.habitLog[S.today] ? cur : null, item: { ...cur, [x.id]: 1 }, say: `Check off the habit "${x.name}" for today`, title: x.name, rep: (S2) => { const y = S2.st.habits.find((z) => z.id === x.id), r = S2.P.habitStats(y, S2.st.habitLog, S2.today); return `"${x.name}" is checked off today: ${r.label}${y.per === 'week' ? `, ${r.week} of ${r.target} this week` : ''}`; } };
  }

  /** the list he used in the last 10 minutes: "add Heat to it", "take Dune off", "mark Dune as watched" */
  let lastL = null; const used = (t) => { if (t && t.text) lastL = { name: t.text.replace(/ list$/i, ''), at: nowMs() }; };
  function onIt(text) {
    if (!lastL || nowMs() - lastL.at > 600e3) return text; let m; const n = lastL.name === 'Groceries' ? 'grocery' : lastL.name, t = String(text).trim().replace(/[.!?]+$/, '');
    if ((m = /^(?:also )?(?:add|put) (.+?) (?:to|on|onto) (?:it|that|that list|this list|there)(?: too)?$/i.exec(t)) || (m = /^(?:also )?(?:add|put) (.+?) (?:on there|in there)(?: too)?$/i.exec(t))) return `add ${m[1]} to my ${n} list`;
    if ((m = /^(?:take|remove|delete) (.+?) (?:off|from)(?: it| there| that list| the list)$|^take (.+?) off$/i.exec(t)) && !/\b(?:day|week|time|monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|today)\b/i.test(t)) return `take ${m[1] || m[2]} off my ${n} list`;
    if ((m = /^(?:mark|check) (.+?) (?:as )?(?:watched|read|packed|bought|seen|got)$/i.exec(t))) return `check ${m[1]} off my ${n} list`; return text;
  }
  /** one of today's top three, checked off */
  function topDone(S, q) { const cur = S.st.days[S.today] ? S.P.normDayPlan(S.st.days[S.today]) : null, b = cur ? best(q, cur.top3.map((x, i) => ({ ...x, i })).filter((x) => x.text && !x.done), (x) => x.text, 0.7)[0] : null; if (!b) return null; const nx = clone(cur); nx.top3[b.x.i].done = true; return { k: 'set', path: 'day:' + S.today, was: cur, item: nx, say: `Check "${b.x.text}" off today's top three`, title: b.x.text, rep: (S2) => { const l = S2.P.dayPlan(S2.st, S2.today).top3.filter((x) => x.text), n = l.filter((x) => !x.done).length; return `"${b.x.text}" is done, ${n ? `${n} of your top ${l.length} left` : 'that was the last of your top ' + l.length}`; } }; }

  async function build(S, d) {
    const P = S.P, T = nowMs(), put = (path, item, x) => ({ k: 'put', path, item, ...x }), one = (kinds, verb) => { const hit = picked(S, d, kinds, verb); if (!hit) { if (d.soft) throw new Stop('', { soft: true }); throw missing(d.src.rest || d.q); } return hit; }, nameOf = (hit) => hit.x.title || hit.x.text;
    const editTask = (hit, f, say, rep) => { const nx = clone(hit.x); f(nx); return { k: 'swap', path: 'task:' + hit.x.id, was: hit.x, item: P.normTask(nx), ref: { k: 'task', id: hit.x.id }, say, title: hit.x.text, rep: () => rep }; };
    switch (d.v) {
      /* lists */
      case 'madd': { const L = d.items.map((x) => P.makeTask({ text: guard(x), status: 'today' }, T)); if (d.day && d.day !== S.today) P.moveTasks(L, L.map((t) => t.id), d.day, T); return { k: 'puts', items: L.map((t) => ({ path: 'task:' + t.id, item: t })), say: `Add ${plural(L.length, 'task')} for ${day0(S, d.day || S.today)}: ${L.map((t) => t.text).join('; ')}`, title: '', rep: (S2) => `${L.filter((t) => S2.tasks.some((x) => x.id === t.id)).length} tasks added: ${L.map((t) => t.text).join('; ')}` }; }
      case 'ladd': {
        const nm = listName(d.name), t = listOf(S, d.name), items = arr(d.items).map((x) => guard(cap(x)));
        if (!t) { if (!items.length && !d.asked) throw new Ask(`What goes on ${said(nm.title)}?`, 'things'); const nt = P.makeTask({ text: guard(nm.title), status: '', checklist: items.map((x, i) => ({ id: 'c' + (i + 1), text: x })) }, T); return put('task:' + nt.id, nt, { ref: { k: 'task', id: nt.id }, say: `Start ${said(nm.title)} with ${items.join(', ')}`, title: nm.title, rep: (S2) => { const x = S2.tasks.find((y) => y.id === nt.id); used(x); return `${nt.text}: ${leftText(x)}`; } }); }
        if (!items.length) throw new Ask(`What should I add to ${said(t.text)}?`, 'things');
        const nx = clone(t), add = [], had = []; let n = Math.max(0, ...nx.checklist.map((c) => +String(c.id).replace(/\D/g, '') || 0));
        for (const x of items) { const c = nx.checklist.find((y) => y.text.toLowerCase() === x.toLowerCase()); if (c && !c.done) had.push(x); else if (c) { c.done = false; add.push(x); } else { nx.checklist.push({ id: 'c' + (++n), text: x, done: false }); add.push(x); } }
        if (!add.length) throw new Stop(`${cap(andList(had))} ${had.length === 1 ? 'is' : 'are'} already on ${said(t.text)}. Nothing was changed.`);
        if (nx.checklist.length > P.MAX.check) nx.checklist = nx.checklist.filter((c) => !c.done); if (nx.checklist.length > P.MAX.check) throw new Stop(`${cap(said(t.text))} is full (${P.MAX.check} things). Clear the done ones first. Nothing was changed.`);
        return setList(S, t, nx, `Add ${andList(add)} to ${said(t.text)}${had.length ? ` (already on it: ${had.join(', ')})` : ''}`, add.join(', '), (x) => `${t.text}: ${leftText(x)}`);
      }
      case 'ltick': case 'loff': return tickOp(S, d);
      case 'lall': { const t = listOf(S, d.name); if (!t || !openItems(t).length) throw new Stop(`Nothing is left on ${said(listName(d.name).title)}. Nothing was changed.`); const nx = clone(t), n = openItems(t).length; nx.checklist = nx.checklist.map((c) => ({ ...c, done: true })); return setList(S, t, nx, `Check off all ${plural(n, 'thing')} left on ${said(t.text)}`, t.text, (x) => `${t.text}: ${leftText(x)}`); }
      case 'lclear': { const t = listOf(S, d.name); if (!t || !t.checklist.length) throw new Stop(`There is nothing on ${said(listName(d.name).title)}. Nothing was changed.`); const nx = clone(t), gone = d.done ? t.checklist.filter((c) => c.done) : t.checklist; if (!gone.length) throw new Stop('Nothing on it is checked off yet. Nothing was changed.'); nx.checklist = d.done ? openItems(t) : []; return setList(S, t, nx, `Clear ${plural(gone.length, 'thing')} from ${said(t.text)}`, t.text, (x) => `${t.text}: ${leftText(x)}`); }
      case 'ldel': { const t = listOf(S, d.name); if (!t) throw new Stop(`You have no ${listName(d.name).title.toLowerCase()}. Nothing was changed.`, { missing: true }); return { k: 'cut', path: 'task:' + t.id, was: t, say: `Delete ${said(t.text)}${t.checklist.length ? ` (${plural(t.checklist.length, 'thing')} on it)` : ''}`, title: t.text }; }

      /* money: the Money page's own rows */
      case 'spend': { moneyOk(S); if (!d.label) throw new Ask(`${usd(d.usd)} on what?`, 'label'); const it = { id: uid('e', T), date: d.day, scope: d.scope, label: guard(cap(d.label)).slice(0, 80), usd: d.usd, essential: false }; return put('spend:' + it.id, it, { money: 1, say: `Log ${usd(d.usd)} spent on ${it.label}, ${day0(S, d.day)}${d.scope === 'business' ? ' (business)' : ''}, in your Money page`, title: it.label, rep: (S2) => { const m1 = S2.today.slice(0, 8) + '01', l = within(rows(S2, 'spend'), { from: m1, to: S2.today }); return `Logged ${usd(it.usd)} on ${it.label}. You logged ${usd(sum(l))} spent this month`; } }); }
      case 'earn': { moneyOk(S); const it = { id: uid('e', T), date: d.day, src: d.src, label: guard(cap(d.label || 'Income')).slice(0, 80), usd: d.usd }; return put('income:' + it.id, it, { money: 1, say: `Log ${usd(d.usd)} income${it.label === 'Income' ? '' : `, ${it.label}`}, ${day0(S, d.day)}, in your Money page`, title: it.label, rep: (S2) => `Logged ${usd(it.usd)} in. Your logged income this month is ${usd(sum(within(rows(S2, 'income'), { from: S2.today.slice(0, 8) + '01', to: S2.today })))}` }); }
      case 'mdel': case 'mfix': {
        moneyOk(S); const k = d.kind || 'spend', l = newest(rows(S, k)), r = d.q ? (best(d.q, l, (x) => x.label || '', 0.6)[0] || {}).x : l[0]; if (!r) throw new Stop(`I cannot find ${d.q ? `"${d.q}"` : 'anything'} in your logged ${k === 'income' ? 'income' : 'spending'}. Nothing was changed.`, { missing: true, links: [MLINK] });
        const nm = `${r.label || 'no label'}, ${usd(r.usd)}, ${day0(S, r.date)}`; if (d.v === 'mdel') return { k: 'cut', path: k + ':' + r.id, was: r, money: 1, say: `Delete the ${k === 'income' ? 'income' : 'expense'} ${nm}`, title: r.label };
        return { k: 'swap', path: k + ':' + r.id, was: r, item: { ...r, usd: d.usd }, money: 1, say: `Change ${nm} to ${usd(d.usd)}`, title: r.label, rep: () => `${r.label} is now ${usd(d.usd)}` };
      }
      case 'gnew': { moneyOk(S); if (!d.usd) throw new Ask(`How much do you want to save${d.label ? ` for ${d.label}` : ''}?`, 'usd'); if (!d.label) throw new Ask('What is the money for?', 'label'); const it = { id: uid('e', T), label: guard(cap(d.label)).slice(0, 80), target: d.usd, saved: 0 }; return put('sgoal:' + it.id, it, { money: 1, say: `Start the savings goal "${it.label}", ${usd(it.target)}`, title: it.label, rep: () => `Savings goal "${it.label}": $0 of ${usd(it.target)}` }); }
      case 'gput': { moneyOk(S); const g = goalHit(S, d.q), nx = { ...g, saved: Math.round(((+g.saved || 0) + d.usd) * 100) / 100 }; return { k: 'swap', path: 'sgoal:' + g.id, was: g, item: nx, money: 1, say: `Write down ${usd(d.usd)} more saved for "${g.label}" (${usd(g.saved || 0)} to ${usd(nx.saved)} of ${usd(g.target)}). I do not move any money`, title: g.label, rep: () => `"${g.label}": ${usd(nx.saved)} of ${usd(g.target)}, ${nx.saved >= g.target ? 'reached' : usd(g.target - nx.saved) + ' to go'}` }; }

      /* habits */
      case 'hadd': { if (!d.name) throw new Ask('Which habit?', 'name'); const x = P.normHabit({ id: uid('h', T), name: guard(d.name), per: d.n ? 'week' : 'day', target: d.n || undefined, created: S.today }); if (habits(S).some((y) => y.name.toLowerCase() === x.name.toLowerCase())) throw new Stop(`You already track "${x.name}". Nothing was changed.`); return put('habit:' + x.id, x, { say: `Track the habit "${x.name}", ${d.n ? `${plural(x.target, 'time')} a week` : 'every day'}`, title: x.name, rep: () => `Habit "${x.name}" added. Say "${x.name.toLowerCase()} habit done" when you did it` }); }
      case 'hdone': return habitDone(S, habitHit(S, d.q));
      case 'hdel': { const x = habitHit(S, d.q); return { k: 'swap', path: 'habit:' + x.id, was: x, item: { ...x, archived: true }, say: `Stop tracking "${x.name}" (its history stays)`, title: x.name, rep: () => `"${x.name}" is no longer tracked` }; }

      /* the Planner, finer */
      case 'ren': { const hit = one(['event', 'task', 'rem'], 'rename'), was = nameOf(hit), t = guard(d.title).slice(0, 200); if (hit.k === 'event' && hit.x.id.startsWith('pws')) throw new Stop('That is a work shift. Change it on your Personal page. Nothing was changed.', { links: [LINK.personal] }); const nx = clone(hit.x); if (hit.k === 'event') nx.title = t; else nx.text = t; return { k: 'swap', path: hit.k + ':' + hit.x.id, was: hit.x, item: hit.k === 'event' ? P.normEvent(nx) : hit.k === 'task' ? P.normTask(nx) : nx, ref: { k: hit.k, id: hit.x.id, occ: hit.occ }, say: `Rename "${was}" to "${t}"`, title: t, rep: () => `It is called "${t}" now` }; }
      case 'prio': { const hit = one(['task'], 'mark'), w = ['no priority', 'top priority', 'medium-high priority', 'low priority'][d.p]; return editTask(hit, (x) => { x.prio = d.p; }, `Give "${hit.x.text}" ${w}`, `"${hit.x.text}" has ${w}`); }
      case 'est': { const hit = one(['task'], 'time'); return editTask(hit, (x) => { x.est = Math.min(1440, d.min); }, `Plan ${durWords(d.min * 60e3)} for "${hit.x.text}"`, `"${hit.x.text}" is planned at ${durWords(d.min * 60e3)}`); }
      case 'some': { const hit = one(['task'], 'put away'); return editTask(hit, (x) => { P.setStatus([x], [x.id], 'someday', T); }, `Put "${hit.x.text}" in Someday (no date)`, `"${hit.x.text}" is in Someday`); }
      case 'inote': { const hit = one(['event', 'task'], 'add the note to'), nx = clone(hit.x), line = guard(cap(d.text)); nx.note = (String(nx.note || '').trim() ? String(nx.note).trimEnd() + '\n' : '') + line; return { k: 'swap', path: hit.k + ':' + hit.x.id, was: hit.x, item: hit.k === 'event' ? P.normEvent(nx) : P.normTask(nx), ref: { k: hit.k, id: hit.x.id, occ: hit.occ }, say: `Add the note "${line}" to "${nameOf(hit)}"`, title: nameOf(hit), rep: () => `"${nameOf(hit)}" has the note: ${line}` }; }
      case 'step': { const hit = one(['task'], 'add steps to'), nx = clone(hit.x); let n = Math.max(0, ...nx.checklist.map((c) => +String(c.id).replace(/\D/g, '') || 0)); for (const x of d.items) nx.checklist.push({ id: 'c' + (++n), text: guard(x), done: false }); return setList(S, hit.x, nx, `Add ${plural(d.items.length, 'step')} to "${hit.x.text}": ${d.items.join(', ')}`, hit.x.text, (x) => `"${hit.x.text}" has ${plural(openItems(x).length, 'open step')}: ${openItems(x).map((c) => c.text).join(', ')}`); }
      case 'reopen': { const l = S.tasks.filter((t) => t.done).sort((a, b) => b.doneAt - a.doneAt), b = best(d.q, l, (t) => t.text, 0.6)[0]; if (!b) throw new Stop(`I cannot find "${d.q}" in your finished tasks. Nothing was changed.`, { missing: true }); const nx = clone(b.x); P.reopen([nx], nx.id, T); return { k: 'swap', path: 'task:' + b.x.id, was: b.x, item: nx, ref: { k: 'task', id: b.x.id }, say: `Open "${b.x.text}" again`, title: b.x.text, rep: () => `"${b.x.text}" is open again` }; }
      case 'swap2': {
        const g = (src) => { const hit = find(S, src, ['event', 'task'], 'swap', 0.6); if (!hit) throw missing(src.rest); const x = hit.x, t = hit.k === 'event' ? { day: hit.occ, a: x.start, b: x.end } : { day: x.due, a: x.time, b: '' }; if (!t.a) throw new Stop(`"${x.title || x.text}" has no time, so there is nothing to swap. Nothing was changed.`); if (hit.k === 'event' && (x.repeat !== 'none' || x.id.startsWith('pws'))) throw new Stop(`"${x.title}" repeats, so I will not swap it. Say "move ${x.title} to ..." for one time. Nothing was changed.`); return { hit, t, n: x.title || x.text }; };
        const A = g(d.a), B = g(d.b); if (A.hit.x.id === B.hit.x.id) throw new Stop('That is the same thing twice. Nothing was changed.');
        const mv = (X, Y) => { const nx = clone(X.hit.x); if (X.hit.k === 'event') { const len = X.t.b ? P.toMin(X.t.b) - P.toMin(X.t.a) : 0; nx.day = Y.t.day; nx.start = Y.t.a; nx.end = len && P.toMin(Y.t.a) + len < 1440 ? P.toHm(P.toMin(Y.t.a) + len) : ''; return { path: 'event:' + nx.id, was: X.hit.x, item: P.normEvent(nx) }; } nx.due = Y.t.day; nx.time = Y.t.a; nx.block = null; return { path: 'task:' + nx.id, was: X.hit.x, item: P.normTask(nx) }; };
        if (wall(A.t.day, A.t.a) <= T || wall(B.t.day, B.t.a) <= T) throw new Stop('One of those has already started. Nothing was changed.');
        const sayA = `${A.n} ${h.at(S, B.t.day, B.t.a)}`, sayB = `${B.n} ${h.at(S, A.t.day, A.t.a)}`; return { k: 'many', items: [mv(A, B), mv(B, A)], say: `Swap them: ${sayA}, ${sayB}`, title: '', rep: () => `${sayA}, ${sayB}` };
      }
      case 'dup': { const hit = one(['event', 'task'], 'copy'), x = hit.x; if (hit.k === 'task') { const t = P.normTask({ ...clone(x), id: P.newId('t'), created: T, due: d.w.day, block: null, recur: null, history: [], status: '' }); return put('task:' + t.id, t, { ref: { k: 'task', id: t.id }, say: `Copy the task "${x.text}" to ${tkWhen(S, t)}`, title: x.text }); } const r = d.w.t ? when(S, d.w, { title: x.title, near: x.start }) : { day: d.w.day, hm: x.start }, len = x.start && x.end ? P.toMin(x.end) - P.toMin(x.start) : 0; const e = P.normEvent({ ...clone(x), id: P.newId('e'), day: r.day, start: r.hm, end: len && P.toMin(r.hm) + len < 1440 ? P.toHm(P.toMin(r.hm) + len) : '', repeat: 'none', until: '', ex: [] }); if (S.st.events.some((y) => y.title === e.title && y.day === e.day && y.start === e.start) || (e.day === hit.occ && e.start === x.start)) throw new Stop(`"${x.title}" is already there, ${evWhen(S, e)}. Nothing was changed.`); return put('event:' + e.id, e, { ref: { k: 'event', id: e.id, occ: e.day }, say: `Copy "${x.title}" to ${evWhen(S, e)}`, title: x.title }); }
      case 'wipe': {
        const day = d.w.day, win = { morning: [0, 720], afternoon: [720, 1020], evening: [1020, 1440], night: [1020, 1440] }[d.w.part] || [0, 1440], nm = d.w.part && day === S.today ? (d.w.part === 'night' ? 'tonight' : 'this ' + d.w.part) : `${day0(S, day)}${d.w.part ? ' ' + d.w.part : ''}`; if (day < S.today) throw new Stop('That day has passed. Nothing was changed.');
        const l = P.expand(S.st.events, day, day).filter((e) => (e.start ? P.toMin(e.start) >= win[0] && P.toMin(e.start) < win[1] && wall(day, e.start) > T : !d.w.part)), keep = l.filter((e) => e.id.startsWith('pws')), go = l.filter((e) => !e.id.startsWith('pws')); const due = S.tasks.filter((t) => !t.done && t.due === day && (!d.w.part || (t.time && P.toMin(t.time) >= win[0] && P.toMin(t.time) < win[1]))).map((t) => t.text); if (!go.length) throw new Stop(due.length ? `Nothing is booked ${/^(?:this|ton|tod|tom)/.test(nm) ? '' : 'on '}${nm}${keep.length ? ' except your work shift' : ''}, so there is nothing to cancel. ${due.length === 1 ? 'One task is' : `${due.length} tasks are`} on the list: ${due.slice(0, 4).join(', ')}. Say "drop the task ${due[0]}" to take it off.` : `${cap(nm)} is already clear${keep.length ? ', except your work shift' : ''}. Nothing was changed.`);
        return { k: 'many', items: go.map((e) => { const x = S.st.events.find((y) => y.id === e.id); if (x.repeat === 'none') return { path: 'event:' + x.id, was: x, item: null }; const nx = clone(x); nx.ex = [...x.ex, day].sort(); return { path: 'event:' + x.id, was: x, item: nx }; }), say: `Clear ${nm}: delete ${go.map((e) => `${e.title}${e.start ? ' (' + P.fmtTime(e.start) + ')' : ''}`).join(', ')}${go.some((e) => e.repeat !== 'none') ? ' (repeats: that day only)' : ''}. Your tasks stay`, title: '', rep: () => `${cap(nm)} is clear, ${plural(go.length, 'event')} deleted` };
      }
      case 'wadd': { const x = P.normWaiting({ id: uid('x', T), text: guard(d.text), who: d.who, since: S.today, due: d.due }); return put('waiting:' + x.id, x, { say: `Waiting on ${x.who}${x.text !== x.who ? ` for "${x.text}"` : ''}${x.due ? ` by ${day0(S, x.due)}` : ''}`, title: x.text, rep: () => `On your waiting list: ${x.who}${x.text !== x.who ? `, ${x.text}` : ''}` }); }
      case 'wdone': { const b = best(d.q, S.st.waiting.filter((x) => !x.done), (x) => x.who + ' ' + x.text, 0.6)[0]; if (!b) { if (d.soft) throw new Stop('', { soft: true }); throw missing(d.q, 'on your waiting list'); } return { k: 'swap', path: 'waiting:' + b.x.id, was: b.x, item: { ...b.x, done: true, doneAt: T }, say: `Take ${b.x.who}${b.x.text !== b.x.who ? ` (${b.x.text})` : ''} off your waiting list`, title: b.x.text, rep: () => `No longer waiting on ${b.x.who}` }; }
      case 'win': { const x = P.normWin({ id: uid('w', T), day: S.today, text: guard(d.text), kind: 'other', source: 'manual' }); return put('win:' + x.id, x, { say: `Log the win "${x.text}"`, title: x.text, rep: (S2) => `Win logged: ${x.text}. ${plural(S2.st.wins.filter((w) => w.day >= P.weekStart(S2.today)).length, 'win')} this week` }); }
      case 'top3': { const cur = clone(P.dayPlan(S.st, d.day)), was = S.st.days[d.day] ? P.normDayPlan(S.st.days[d.day]) : null; cur.top3 = [0, 1, 2].map((i) => ({ text: d.items[i] ? guard(d.items[i]).slice(0, 120) : '', done: false, task: '' })); const old = was ? was.top3.filter((x) => x.text).map((x) => x.text) : []; return { k: 'set', path: 'day:' + d.day, was, item: P.normDayPlan(cur), say: `Set the top ${d.items.length} for ${day0(S, d.day)}: ${d.items.map((x, i) => `${i + 1}) ${x}`).join(' ')}${old.length ? ` (now: ${old.join('; ')})` : ''}`, title: '', rep: (S2) => `Top ${d.items.length} for ${day0(S2, d.day)}: ${P.dayPlan(S2.st, d.day).top3.filter((x) => x.text).map((x) => x.text).join('; ')}` }; }
      case 'focus': { const end = d.day === S.today ? T : wall(d.day, '12:00') + d.min * 60e3, x = P.normSession({ id: uid('s', T), title: guard(d.title), start: end - d.min * 60e3, end, plan: Math.min(600, d.min), mins: Math.min(600, d.min), full: true, outcome: 'progress', day: d.day }); return put('sess:' + x.id, x, { say: `Log ${durWords(d.min * 60e3)} of focus${d.title !== 'Focus' ? ` on "${d.title}"` : ''}, ${day0(S, d.day)}`, title: d.title, rep: (S2) => { const w = P.focusWeek(S2.st.focus, S2.tasks, S2.today); return `Logged. ${durWords(w.mins * 60e3)} of focus this week`; } }); }
      case 'snooze': {
        const up = S.asst.reminders.filter((r) => r.at || r.fired), fired = up.filter((r) => r.fired && T - r.fired < 864e5).sort((a, b) => b.fired - a.fired), r = d.q ? (best(d.q, up.filter((x) => !x.fired).concat(fired), (x) => x.text, 0.6)[0] || {}).x : fired[0] || up.filter((x) => !x.fired).sort((a, b) => a.at - b.at)[0];
        if (!r) throw new Stop('No reminder to snooze. Nothing was changed.'); const at = d.ms ? Math.max(T, r.fired ? T : r.at) + d.ms : when(S, d.w, { title: r.text, needTime: true, whenQ: 'Until when?' }).at, nx = { ...r, at, fired: 0 };
        return { k: 'swap', path: 'rem:' + r.id, was: r, item: nx, ref: { k: 'rem', id: r.id }, say: `Remind you again ${msWhen(S, at)}: "${r.text}"`, title: r.text };
      }
      default: return null;
    }
  }

  /* ---------------------------------------------------------------------------------------------- started at once: timers and the stopwatch */
  const tname = (t) => (t.label ? `${t.label} timer` : `${durWords(t.dur).replace(/ (hour|minute|second)s?$/, '-$1')} timer`);
  const pickT = (S, q, l) => { if (!l.length) throw new Stop('No timer is running.', { links: [] }); if (!q) { if (l.length === 1) return l[0]; const run = l.slice().sort((a, b) => (a.left != null) - (b.left != null) || a.end - b.end); throw new Stop(`You have ${l.length} timers: ${andList(run.map(tname))}. Say which one, or "cancel all timers".`); } const d = readDur(q), x = d ? l.find((t) => t.dur === d.ms) : (best(q, l, (t) => t.label, 0.6)[0] || {}).x; if (!x) throw new Stop(`I have no "${q}" timer. Running: ${andList(l.map(tname))}.`); return x; };
  const clock = (S, ms) => { const q = new Date(ms); return S.P.fmtTime(`${String(q.getHours()).padStart(2, '0')}:${String(q.getMinutes()).padStart(2, '0')}`); };
  const gauge = (S, t, left) => ({ kind: 'gauge', title: cap(tname(t)), unit: 'min', data: { value: Math.round(left / 6e3) / 10, min: 0, max: Math.round(t.dur / 6e3) / 10, words: t.left != null ? 'paused' : `rings at ${clock(S, t.end)}` }, from: 'This phone' });
  /** -> { ops, text, visual? } : act.js saves it at once and puts it on the undo list */
  function instant(S, d) {
    const T = nowMs(), L = S.tm.timers, sw = (x, item) => ({ k: 'swap', path: 'timer:' + x.id, was: x, item });
    if (d.v === 'timer') {
      if (!d.ms) throw new Ask('For how long?', 'dur'); if (d.ms < 1000 || d.ms > 24 * 3600e3) throw new Stop('A timer runs from 1 second to 24 hours. For later than that, say "remind me tomorrow at 9".');
      if (L.length >= 12) throw new Stop('You already have 12 timers. Say "cancel all timers" first.');
      const t = { id: uid('t', T), label: d.label ? cap(guard(d.label)).slice(0, 60) : '', dur: d.ms, end: T + d.ms, left: null };
      return { ops: [{ k: 'put', path: 'timer:' + t.id, item: t, say: `Start the ${tname(t)}` }], text: `${t.label ? t.label + ': ' : ''}${durWords(d.ms)}, started. It rings at ${clock(S, t.end)}.\nKeep this page open to hear it; with the phone locked, use the Clock app.`, say: `${durWords(d.ms)}, starting now.`, timer: t };
    }
    if (d.v === 'tmod') {
      if (d.act === 'stop' && (d.all || (!d.q && L.length === 1))) { if (!L.length) throw new Stop('No timer is running.'); return { ops: L.map((x) => ({ k: 'cut', path: 'timer:' + x.id, was: x, say: `Stop the ${tname(x)}` })), text: L.length === 1 ? `Stopped the ${tname(L[0])}. It had ${leftWords(L[0].left != null ? L[0].left : L[0].end - T)} left.` : `Stopped all ${L.length} timers.` }; }
      const x = pickT(S, d.q, d.act === 'resume' && !d.q && L.filter((t) => t.left != null).length ? L.filter((t) => t.left != null) : L), left = x.left != null ? x.left : Math.max(0, x.end - T);
      if (d.act === 'stop') return { ops: [{ k: 'cut', path: 'timer:' + x.id, was: x, say: `Stop the ${tname(x)}` }], text: `Stopped the ${tname(x)}. It had ${leftWords(left)} left.` };
      if (d.act === 'pause') { if (x.left != null) throw new Stop(`The ${tname(x)} is already paused, ${leftWords(left)} left.`); return { ops: [{ ...sw(x, { ...x, left }), say: `Pause the ${tname(x)}` }], text: `Paused the ${tname(x)}, ${leftWords(left)} left. Say "resume the timer".` }; }
      if (d.act === 'resume') { if (x.left == null) throw new Stop(`The ${tname(x)} is already running, ${leftWords(left)} left.`); const n = { ...x, left: null, end: T + left }; return { ops: [{ ...sw(x, n), say: `Resume the ${tname(x)}` }], text: `Running again: ${leftWords(left)} left, until ${clock(S, n.end)}.`, visual: gauge(S, n, left) }; }
      if (d.act === 'restart') { const n = { ...x, left: null, end: T + x.dur }; return { ops: [{ ...sw(x, n), say: `Restart the ${tname(x)}` }], text: `Started over: ${durWords(x.dur)}, until ${clock(S, n.end)}.`, visual: gauge(S, n, x.dur) }; }
      const nl = left + d.by; if (nl < 1000) throw new Stop(`Only ${leftWords(left)} left, so I cannot take off ${durWords(-d.by)}. Say "stop the timer" to end it.`); const n = { ...x, dur: Math.max(x.dur + d.by, nl), end: x.left != null ? x.end : T + nl, left: x.left != null ? nl : null };
      return { ops: [{ ...sw(x, n), say: `${d.by > 0 ? 'Add' : 'Take off'} ${durWords(Math.abs(d.by))}` }], text: `${durWords(Math.abs(d.by))} ${d.by > 0 ? 'added' : 'taken off'}: ${leftWords(nl)} left${n.left == null ? `, until ${clock(S, n.end)}` : ', still paused'}.`, visual: gauge(S, n, nl) };
    }
    const w = S.tm.watch[0], tot = w ? w.acc + (w.run ? T - w.start : 0) : 0;
    if (d.act === 'start') { if (w && w.run) throw new Stop(`The stopwatch is already running: ${durWords(tot)}.`); const n = { id: w ? w.id : 'sw', start: T, acc: w ? w.acc : 0, run: true }; return { ops: [w ? { k: 'swap', path: 'watch:' + w.id, was: w, item: n, say: 'Start the stopwatch' } : { k: 'put', path: 'watch:sw', item: n, say: 'Start the stopwatch' }], text: w && w.acc ? `Stopwatch running again from ${durWords(w.acc)}.` : 'Stopwatch started. Say "stop the stopwatch".' }; }
    if (!w) throw new Stop('The stopwatch is not running.');
    if (d.act === 'reset') return { ops: [{ k: 'cut', path: 'watch:' + w.id, was: w, say: 'Clear the stopwatch' }], text: `Stopwatch cleared. It was at ${durWords(tot)}.` };
    if (!w.run) throw new Stop(`The stopwatch is stopped at ${durWords(tot)}. Say "reset the stopwatch" to clear it.`);
    return { ops: [{ k: 'swap', path: 'watch:' + w.id, was: w, item: { ...w, acc: tot, run: false }, say: 'Stop the stopwatch' }], text: `Stopped at ${durWords(tot)}.` };
  }

  /* ---------------------------------------------------------------------------------------------- answers: nothing is changed. null = not in his things, another part answers */
  async function read(S, d) {
    const P = S.P, T = nowMs(), today = S.today, ph = 'On this phone', R = (text, x) => ({ text, from: 'The Planner on this phone', links: [LINK.planner], ...x });
    switch (d.v) {
      case 'coin': return R(rand() < 0.5 ? 'Heads.' : 'Tails.', { from: '', links: [] });
      case 'dice': { const l = Array.from({ length: Math.max(1, d.n) }, () => 1 + Math.floor(rand() * d.of)); return R(l.length === 1 ? `${l[0]}.` : `${l.join(', ')}: ${l.reduce((a, b) => a + b, 0)} in all.`, { from: '', links: [] }); }
      case 'rnd': return R(`${d.a + Math.floor(rand() * (d.b - d.a + 1))}.`, { from: '', links: [] });
      case 'choose': return R(`${cap(d.l[Math.floor(rand() * d.l.length)])}. That was a coin toss, not advice.`, { from: '', links: [] });
      case 'tread': { const L = S.tm.timers.filter((t) => t.left != null || t.end > T).filter((t) => !d.q || !t.label || score(d.q, t.label) >= 0.6 || readDur(d.q)); if (!L.length) return d.soft ? null : R(S.tm.timers.length ? `I have no "${d.q}" timer.` : 'No timer is running. Say "set a timer for 10 minutes".', { from: ph, links: [] }); const lf = (t) => (t.left != null ? t.left : t.end - T), l = L.slice().sort((a, b) => lf(a) - lf(b)); return R((d.rings ? 'It rings by itself while this page is open.\n' : '') + l.map((t) => `${l.length > 1 || t.label ? cap(tname(t)) + ': ' : ''}${leftWords(lf(t))} left${t.left != null ? ' (paused)' : `, until ${clock(S, t.end)}`}`).join('\n') + (l.length === 1 ? '.' : ''), { from: ph, links: [], visual: gauge(S, l[0], lf(l[0])) }); }
      case 'watchread': { const w = S.tm.watch[0]; return R(w ? `${durWords(w.acc + (w.run ? T - w.start : 0))}${w.run ? '' : ' (stopped)'}.` : 'The stopwatch is not running.', { from: ph, links: [] }); }
      case 'lread': {
        const L = listTasks(S); if (d.all) return R(L.length ? `${plural(L.length, 'list')}:\n${L.map((t) => `${t.text}: ${leftText(t)}`).join('\n')}` : 'You have no lists yet. Say "add milk and eggs to my grocery list".');
        const t = listOf(S, d.name), nm = listName(d.name); used(t); if (!t) return R(`You have no ${nm.title === 'Groceries' ? 'grocery list' : nm.title.toLowerCase()} yet. Say "add ... to my ${nm.title === 'Groceries' ? 'grocery list' : nm.title.toLowerCase()}".`);
        const o = openItems(t); return R(o.length ? `${t.text}, ${plural(o.length, 'thing')}:\n${o.map((c) => `- ${c.text}`).join('\n')}` : `${t.text}: nothing left on it.`, { say: o.length ? `${plural(o.length, 'thing')}: ${o.map((c) => c.text).join(', ')}.` : 'Nothing left on it.', copy: o.length ? o.map((c) => c.text).join('\n') : undefined });
      }
      case 'mread': {
        const X = { from: 'Your own entries on the Money page, this phone only', links: [MLINK] }; if (S.bad.money) return R('Your saved Money entries could not be read. Open the Money page to look at them.', X);
        if (d.kind === 'goal') { const all = arr(S.mon.goals).filter((g) => g && g.label && g.target); if (!all.length) return null; const g = d.q ? goalHit(S, d.q, true) : null; if (d.q && !g) return null; const l = g ? [g] : all; return R(l.map((x) => `${x.label}: ${usd(x.saved || 0)} of ${usd(x.target)}, ${(x.saved || 0) >= x.target ? 'reached' : usd(x.target - (x.saved || 0)) + ' to go'}.`).join('\n'), { ...X, visual: { kind: 'compare', title: 'Savings', unit: '$', data: { items: l.slice(0, 6).map((x) => ({ name: x.label, value: x.saved || 0, max: x.target })) }, from: X.from, private: true } }); }
        const all = rows(S, d.kind === 'income' ? 'income' : 'spend'); if (!all.length) return null;
        let l = within(all, d.sp); if (d.q) { const g = GROUP.find((y) => y[0].test(d.q)); l = l.filter((r) => score(d.q, r.label || '') >= 0.6 || (g && g[1].test(r.label || ''))); }
        if (!l.length) return R(`Nothing logged${d.q ? ` on ${d.q}` : ''} ${d.sp.name}.`, X);
        if (d.kind === 'big') { const b = l.slice().sort((a, c) => c.usd - a.usd)[0]; return R(`${usd(b.usd)} on ${b.label || 'no label'}, ${day0(S, b.date)}: your biggest ${d.sp.name}.`, X); }
        const by = new Map(); for (const r of l) { const k = (r.label || 'No label').toLowerCase(); by.set(k, { n: r.label || 'No label', v: Math.round(((by.get(k) || { v: 0 }).v + r.usd) * 100) / 100 }); } const top = [...by.values()].sort((a, b) => b.v - a.v);
        return R(`${usd(sum(l))} ${d.kind === 'income' ? 'in' : 'spent'}${d.q ? ` on ${d.q}` : ''} ${d.sp.name}, ${plural(l.length, 'entry', 'entries')} you logged.${top.length > 1 ? '\n' + top.slice(0, 5).map((x) => `${x.n}: ${usd(x.v)}`).join('\n') : ''}`, { ...X, say: `${usd(sum(l))} ${d.sp.name}.`, visual: top.length > 1 ? { kind: 'bars', title: `${d.kind === 'income' ? 'Income' : 'Spending'} ${d.sp.name}`, unit: '$', data: { items: top.slice(0, 6).map((x) => [x.n, x.v]) }, from: X.from, private: true } : undefined });
      }
      case 'mfirm': return R('Eval fees and payouts come in from the money file by themselves, so I do not log them again: they would count twice. Nothing was changed.', { from: 'The Money page', links: [MLINK] });
      case 'hread': {
        const l = habits(S); if (!l.length) return d.soft ? null : R('You have no habits yet. Say "add a habit: read 10 pages".');
        if (d.q) { const x = habitHit(S, d.q, true); if (!x) return null; const r = P.habitStats(x, S.st.habitLog, today); return R(`${x.name}: ${r.label}${r.today ? ', done today' : ', not yet today'}${x.per === 'week' ? `, ${r.week} of ${r.target} this week` : ''}.`); }
        const st = l.map((x) => ({ x, r: P.habitStats(x, S.st.habitLog, today) })), left = st.filter((y) => !y.r.today && !(y.x.per === 'week' && y.r.week >= y.r.target)); return R(`${left.length ? `${left.length} of ${l.length} left today: ${left.map((y) => y.x.name).join(', ')}.` : 'All done for today.'}\n${st.map((y) => `${y.x.name}: ${y.r.label}${y.r.today ? ' (done)' : ''}`).join('\n')}`, { say: left.length ? `${left.length} left: ${left.map((y) => y.x.name).join(', ')}.` : 'All your habits are done for today.', visual: { kind: 'steps', title: 'Habits today', data: { items: st.slice(0, 8).map((y) => ({ t: y.x.name, done: y.r.today })) }, from: 'The Planner on this phone', private: true } });
      }
      case 'wread': { const l = S.st.waiting.filter((x) => !x.done); return R(l.length ? `Waiting on ${plural(l.length, 'thing')}:\n${l.slice(0, 8).map((x) => `${x.who || x.text}${x.who && x.text !== x.who ? `: ${x.text}` : ''}${x.since ? ` (${P.daysBetween(x.since, today) || 'since today'}${P.daysBetween(x.since, today) ? ` ${P.daysBetween(x.since, today) === 1 ? 'day' : 'days'}` : ''})` : ''}${x.due && x.due < today ? ', late' : ''}`).join('\n')}` : 'You are not waiting on anyone. Say "waiting on Sam for the contract".'); }
      case 'winread': { const l = S.st.wins.filter((x) => x.day >= d.sp.from && x.day <= d.sp.to); return R(l.length ? `${plural(l.length, 'win')} ${d.sp.name}:\n${l.slice(-8).map((x) => `- ${x.text}`).join('\n')}` : `No wins written down ${d.sp.name}. Say "log a win: ...".`); }
      case 'topread': { const l = P.dayPlan(S.st, d.day).top3.filter((x) => x.text); return R(l.length ? `Top ${l.length} ${day0(S, d.day)}:\n${l.map((x, i) => `${i + 1}. ${x.text}${x.done ? ' (done)' : ''}`).join('\n')}` : `No top three set for ${day0(S, d.day)}. Say "my top three are ..., ... and ...".`); }
      case 'fread': { const w = P.focusWeek(S.st.focus, S.tasks, today); return R(w.sessions ? `${durWords(w.mins * 60e3)} of focus this week, in ${plural(w.sessions, 'session')}.` : 'No focus logged this week. Say "start a focus session" or "log 45 minutes of focus on the proposal".'); }
      case 'didread': {
        const inS = (ms) => { const k = P.dayOf(new Date(ms)); return k >= d.sp.from && k <= d.sp.to; }, t = S.tasks.filter((x) => x.done && x.doneAt && inS(x.doneAt)).map((x) => x.text), hb = []; for (let k = d.sp.from, i = 0; k <= d.sp.to && i < 400; k = P.addDays(k, 1), i++) for (const x of S.st.habits) if (S.st.habitLog[k] && S.st.habitLog[k][x.id]) hb.push(x.name);
        const w = S.st.wins.filter((x) => x.day >= d.sp.from && x.day <= d.sp.to).map((x) => x.text), f = S.st.focus.filter((x) => inS(x.start)).reduce((a, x) => a + (x.mins || 0), 0); if (!t.length && !hb.length && !w.length && !f) return S.tasks.length || S.st.habits.length ? R(`Nothing checked off ${d.sp.name} yet.`) : null;
        return R([t.length ? `${plural(t.length, 'task')} done ${d.sp.name}: ${t.slice(0, 6).join('; ')}${t.length > 6 ? ` and ${t.length - 6} more` : ''}.` : `No task finished ${d.sp.name}.`, hb.length ? `Habits: ${[...new Set(hb)].map((x) => { const n = hb.filter((y) => y === x).length; return n > 1 ? `${x} x${n}` : x; }).join(', ')}.` : '', f ? `Focus: ${durWords(f * 60e3)}.` : '', w.length ? `Wins: ${w.join('; ')}.` : ''].filter(Boolean).join('\n'));
      }
      case 'late': { const l = S.tasks.filter((t) => P.isOverdue(t, today)).sort(P.sortTasks); return R(l.length ? `${plural(l.length, 'task')} overdue:\n${l.slice(0, 8).map((t) => `- ${t.text} (${day0(S, t.due)})`).join('\n')}\nSay "move overdue to tomorrow".` : 'Nothing is overdue.'); }
      case 'free': {
        const w = d.w; if (w.t && !w.t.ap && !w.part && w.t.h <= 12) w.t = { ...w.t, ap: w.t.h === 12 || w.t.h < 8 ? 'pm' : 'am' }; const r = w.t || w.rel || w.mid ? when(S, w, {}) : null, day = r ? r.day : w.day || today, busy = busyOf(S, day);
        if (r && r.hm) { const a = P.toMin(r.hm), b = r.end ? P.toMin(r.end) : a + 60, hit = busy.filter((x) => x.a < b && a < x.b); return R(hit.length ? `No: ${hit.slice(0, 3).map((x) => `${x.t} (${P.fmtTime(P.toHm(x.a))} to ${P.fmtTime(P.toHm(x.b % 1440))})`).join(', ')}.` : `Yes, you are free ${h.at(S, day, r.hm)}${r.end ? ` to ${P.fmtTime(r.end)}` : ''}. Nothing on your Planner then.`); }
        const win = { morning: [0, 720], afternoon: [720, 1020], evening: [1020, 1440], night: [1020, 1440] }[w.part] || [0, 1440], from = day === today ? Math.max(win[0], S.min) : win[0], l = busy.filter((x) => x.b > from && x.a < win[1]), ad = P.expand(S.st.events, day, day).filter((e) => !e.start).map((e) => e.title), nm = w.part && day === today ? (w.part === 'night' ? 'tonight' : 'this ' + w.part) : day0(S, day) + (w.part ? ' ' + w.part : '');
        return R(l.length || ad.length ? `${cap(nm)} you have ${andList(l.slice(0, 4).map((x) => `${x.t} at ${P.fmtTime(P.toHm(x.a))}`).concat(ad.map((x) => `${x} (all day)`)))}.${l.length ? ` ${gapText(S, day, busy)}` : ''}` : `${cap(nm)} is free. Nothing on your Planner.`);
      }
      case 'pinq': {
        const q = tokens(d.q).filter((x) => x.length > 2), l = arr(S.per && S.per.notes).filter((n) => n && typeof n.text === 'string' && n.text && q.length && (d.all ? q.length > 1 : true) && q.every((a) => tokens(n.text).some((b) => fuzzyEq(a, b)))); if (!l.length) return null;
        return R(l.slice(0, 3).map((n) => cut(n.text, 300)).join('\n'), { from: 'Your Personal page, this phone only', links: [LINK.personal] });
      }
      case 'billq': {
        const l = h.billsNext(S), X = { from: 'Your Personal page, this phone only', links: [LINK.personal] }; if (!l.length) return null; const say1 = (x) => `${x.b.name}${+x.b.amount ? `, ${usd(+x.b.amount)}` : ''}`;
        if (d.day) { const k = l.filter((x) => x.day === d.day); return k.length ? R(`${cap(day0(S, d.day))}: ${k.map(say1).join('; ')}.`, X) : null; }
        const x = l[0], n = P.daysBetween(today, x.day); return R(`${say1(x)}, ${day0(S, x.day)}${n > 1 ? `, in ${n} days` : ''}.`, X);
      }
      case 'dayq': {                                                  // only his own things; none = the others answer
        const T1 = S.tasks.filter((x) => !x.done && (x.due === d.day || (d.day === today && (P.isToday(x, today) || P.isOverdue(x, today))))), E = P.expand(S.st.events, d.day, d.day).filter((e) => d.day !== today || !e.start || P.toMin(e.start) > S.min); const M1 = ((S.asst && S.asst.reminders) || []).filter((r) => !r.fired && r.at && P.dayOf(new Date(r.at)) === d.day).sort((a, b) => a.at - b.at); if (!T1.length && !E.length && !M1.length) return null;
        return R(`${cap(day0(S, d.day))}:\n${E.map((e) => `- ${e.title}${e.start ? `, ${P.fmtTime(e.start)}` : ', all day'}`).concat(T1.map((x) => `- ${x.text}${x.time ? `, ${P.fmtTime(x.time)}` : ''}`)).concat(M1.map((r) => { const t = new Date(r.at); return `- ${r.text}, reminder ${P.fmtTime(`${String(t.getHours()).padStart(2, '0')}:${String(t.getMinutes()).padStart(2, '0')}`)}`; })).slice(0, 10).join('\n')}`);
      }
      case 'atq': { const w = d.w; if (w.t && !w.t.ap && !w.part && w.t.h <= 12) w.t = { ...w.t, ap: w.t.h === 12 || w.t.h < 8 ? 'pm' : 'am' }; const r = when(S, w, {}), a = P.toMin(r.hm), hit = busyOf(S, r.day).filter((x) => x.a < a + 60 && a < x.b); return hit.length ? R(hit.slice(0, 3).map((x) => `${x.t}, ${day0(S, r.day)}, ${P.fmtTime(P.toHm(x.a))} to ${P.fmtTime(P.toHm(x.b % 1440))}.`).join('\n')) : null; }
      case 'didq': {
        const open = S.tasks.filter((x) => !x.done), done = S.tasks.filter((x) => x.done), a = best(d.q, open, (x) => x.text, 0.6)[0], b = best(d.q, done, (x) => x.text, 0.6)[0]; if (!a && !b) return null;
        if (a && (!b || a.s >= b.s)) return R(`Not yet: "${a.x.text}" is still open${a.x.due ? `, due ${day0(S, a.x.due)}` : ''}. Say "finish ${a.x.text}" when it is done.`); return R(`Yes, "${b.x.text}" is done${b.x.doneAt ? `, ${day0(S, P.dayOf(new Date(b.x.doneAt)))}` : ''}.`);
      }
      case 'gaps': return R(`${cap(day0(S, d.day))}: ${gapText(S, d.day, busyOf(S, d.day))}`);
      case 'when': {
        let hit = null; try { hit = find(S, { rest: d.q }, ['event', 'task', 'rem'], 'find', 0.99); } catch (e) { if (e instanceof Ask) { const l = String(e.message).split('\n').slice(1); return R(l.map((x) => x.replace(/^\d\. /, '')).join('\n')); } throw e; }
        if (!hit) return null; const nm = hit.x.title || hit.x.text, day = hit.k === 'event' ? hit.occ : hit.k === 'task' ? hit.x.due : P.dayOf(new Date(hit.x.at)), hm = hit.k === 'event' ? hit.x.start : hit.k === 'task' ? hit.x.time : clockHm(hit.x.at);
        if (!day) return R(`"${nm}" is on your list with no date.`); const at = hm ? wall(day, hm) - T : null, n = P.daysBetween(today, day), left = at != null && at > 0 && at < 864e5 ? `in ${durWords(Math.ceil(at / 60e3) * 60e3)}` : n > 1 ? `in ${plural(n, 'day')}` : '';
        return R(`${nm}: ${hit.k === 'event' ? evWhen(S, hit.x, hit.occ) : hit.k === 'task' ? tkWhen(S, hit.x) : msWhen(S, hit.x.at)}${left ? `, ${left}` : ''}.${hit.x.note ? `\nNote: ${cut(hit.x.note, 300)}` : ''}${hit.x.loc ? `\nWhere: ${hit.x.loc}` : ''}`);
      }
      case 'nread': { const l = S.st.notes.filter((n) => n.day === d.day && n.text.trim() && (!d.journal || /^journal$/i.test(n.title))); return R(l.length ? l.map((n) => `${n.title}:\n${n.text.trim().slice(0, 1200)}`).join('\n\n') : `Nothing written ${d.journal ? 'in your journal ' : ''}${day0(S, d.day)}. Say "journal: ..." or "note: ...".`); }
      case 'dial': {
        const n0 = /^\+?[\d() -]{7,}$/.test(d.q) ? d.q : '', src = [...S.asst.facts, ...S.mem.items].map((x) => String(x.text || '')), who = d.q, num = n0 || src.filter((t) => tokens(t).some((a) => tokens(who).some((b) => a === b || fuzzyEq(a, b)))).map((t) => (/(\+?\d[\d() .-]{8,}\d)/.exec(t) || /\b(\d{3}[-. ]\d{4})\b/.exec(t) || [])[1]).filter(Boolean)[0]; if (!num) return tokens(who).length && /^(?:mom|dad|sam|\w+)$/i.test(who) ? { text: `I have no number for ${cap(who)}. Say "remember ${cap(who)}'s number is ..." once, and I will have it. I never call by myself.`, from: ph, links: [] } : null;
        const dg = num.replace(/[^\d+]/g, ''); return { text: `${n0 ? 'The number' : cap(who)}: ${num.trim()}. You press call yourself.`, copy: num.trim(), apps: [{ href: 'tel:' + dg, label: `Call ${n0 ? num.trim() : cap(who)}` }, { href: 'sms:' + dg, label: 'Text' }], from: ph, links: [] };
      }
      default: return null;
    }
  }
  const clockHm = (ms) => { const q = new Date(ms); return `${String(q.getHours()).padStart(2, '0')}:${String(q.getMinutes()).padStart(2, '0')}`; };
  function busyOf(S, day) {
    const P = S.P, l = []; for (const e of P.expand(S.st.events, day, day)) if (e.start) l.push({ t: e.title, a: P.toMin(e.start), b: e.end ? P.toMin(e.end) : P.toMin(e.start) + 60 });
    for (const t of S.tasks) if (!t.done && t.due === day && t.time) l.push({ t: t.text, a: P.toMin(t.time), b: P.toMin(t.time) + (t.est || 30) }); for (const f of P.fixedOn(S.st.prefs.fixed, day)) if (f.kind !== 'sleep') l.push({ t: f.label, a: f.s, b: f.e });
    if (S.per) for (const x of shiftsFrom(S, wall(day, '00:00'), 1)) if (x.day === day && !S.st.events.some((e) => e.id.startsWith('pws' + x.shift.id + 'd'))) l.push({ t: 'Work', a: P.toMin(x.shift.start), b: x.shift.end > x.shift.start ? P.toMin(x.shift.end) : 1440 });
    return l.sort((x, y) => x.a - y.a);
  }
  function gapText(S, day, busy) {
    const P = S.P, W = P.dayWindow(S.st.prefs); let a = day === S.today ? Math.max(W.wake, Math.ceil(S.min / 5) * 5) : W.wake; const out = [], z = W.sleep > W.wake ? W.sleep : 1439;
    for (const x of busy) { if (x.a - a >= 30) out.push([a, Math.min(x.a, z)]); a = Math.max(a, x.b); } if (z - a >= 30) out.push([a, z]);
    const l = out.filter((x) => x[1] - x[0] >= 30); return l.length ? `Free ${andList(l.slice(0, 4).map((x) => `${P.fmtTime(P.toHm(x[0]))} to ${P.fmtTime(P.toHm(x[1]))}`))}.` : 'No free half hour left.';
  }
  /** a number he told JARVIS once ("remember Sam's number is 410 555 0137"), for his own Messages app */
  const numberOf = (S, who) => { const w = tokens(who); if (!w.length) return ''; for (const x of [...S.mem.items, ...S.asst.facts]) { const t = String(x.text || ''), m = /(\+?\d[\d() .-]{8,}\d)/.exec(t); if (m && w.every((a) => tokens(t).some((b) => a === b))) return m[1].replace(/[^\d+]/g, ''); } return ''; };
  return { build, read, instant, numberOf, topDone, onIt, tick: (S, q) => tick(S, splitItems(q)), tickOp, habitHit, habitDone, openItems, listTasks, tname };
}
export default createMore;
