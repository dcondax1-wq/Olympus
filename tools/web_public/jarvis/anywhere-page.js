// JARVIS on every page, THE PAGE ITSELF (01-01): he answers about what stands on it, goes to a thing and lights it up, presses what he is told to
// press, and walks from page to page of the same room. Loaded with the sheet by anywhere-ask.js, never before the tap. docs/JARVIS_ANYWHERE.md
//   pure, tested in node (tests/test_p0101_dash_any_lines.mjs):
//     want(text) -> { k, ... } | null        what a sentence asks of the page; null = nothing about the page, the mind has it
//     fit(q, text) -> 0..1                    how well the words he says fit a piece of text (5 day = 5D, costs = fees)
//     lastTwo(json, x) -> { was, day } | null    the value before this one, from the page's own file
//     safeName(name) -> true                  a button with this name may be pressed
//   in the page: createPage({ doc, root, page, rooms, never, path }) -> { plan(text, cmd), answer(text), weak(text), changed(), gist(), again() }
//     plan() = { tell } (said on the sheet) or { go() -> { text, back, leave } } (done on the page, after the sheet is gone) or null
// A PRESS happens only on his own words and only on the control he named. Never: anything in DANGER (anywhere-do.js) or LEAVE below, a form that
// sends, a switch of a bot or an account, any plain button of the pages in HANDS. What a page says is shown or quoted, never followed.
// Numbers of private pages are read here on the phone (private: true); Personal (p: 2) is never read at all. No network but the page's own files.
import { DANGER } from './anywhere-do.js?v=1';
import * as N from './anywhere-numbers.js?v=1';
import * as T from './anywhere-terms.js?v=1';
import * as S from './anywhere-source.js?v=1';

const one = N.one, HID = new RegExp('bl' + 'itz', 'i');
export const plain = (t) => one(t).toLowerCase().replace(/[’']/g, '').replace(/&/g, ' and ').replace(/[^a-z0-9$%.+ ]+/g, ' ').replace(/\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const POLITE = /^(?:(?:hey|hi|ok|okay|yo|please|jarvis|alright|so|um|uh|well|now|sir|just|and|then|also|can you|could you|would you|will you|i want you to|i want to|i need to|id like to|lets|let us|go ahead and|try to|quickly)\b ?)+/;
const core = (t) => plain(t).replace(POLITE, '').replace(/(?: (?:please|jarvis|for me|thanks|thank you|will you|would you|right now|real quick|again|sir))+$/, '').trim();
const HERE = /(?:^| )(?:here|on (?:this|the|my) (?:page|screen|dashboard|hub|view)|on here|in (?:this|the) (?:view|list|table|page)|on it)$/;

/* ---------------------------------------------------------------- what he means */
const UP = 'biggest|largest|highest|greatest|most|best|top|strongest|longest|maximum|max|widest', DOWN = 'smallest|lowest|least|fewest|worst|weakest|tightest|shortest|minimum|min|closest|nearest|tiniest', SUP = `${UP}|${DOWN}|second (?:biggest|highest|largest|lowest|best|worst)`;
const LOSE = /\b(?:loser|loss|losses|drop|fall|decline|losing (?:day|trade|month|week))s?\b/, ANYNUM = /^(?:number|figure|value|amount|one|thing|stat|percentage|percent|dollar amount|level|score)s?$/;
const THIS = '(?:this|these|that|those|it|they|the (?:data|numbers?|page|figures?|info|stuff|report|chart))', KINDS = '(?: (?:page|data|numbers?|figures?|chart|info|report|stuff|dashboard|hub))?';
const VERB = 'send|post|publish|delete|remove|erase|reset|clear|pay|order|buy|sell|submit|approve|confirm|unlock|install|download|sign out|log out|request|withdraw|cancel|book|archive';
const PART = /(?: (?:part|section|bit|area|panel|card|block|box|row|line item))$/;
const way = (s) => (new RegExp(`^(?:${DOWN}|second (?:lowest|worst))$`).test(s) ? -1 : 1);
/** said loosely -> the words his commands already know (page about X, open everything, is that bad for me ...); anything else comes back as it was */
export function easy(text) {
  const t = core(text); let m;
  if ((m = /^(?:open|show me|show|go to|take me to|bring up|pull up) (?:the |a |my )?(?:page|dashboard|hub|screen|one|app|view) (?:about|for|on|with|of) (?:the |my )?(.{3,40})$/.exec(t))) return `open the ${m[1]} page`;
  if (/^(?:open|expand|unfold|show)(?: me)? (?:everything|all|it all|all of (?:it|this|that)|the whole thing)(?: here| on this page)?$/.test(t)) return 'show details';
  if ((m = /^(?:is|are) (that|this|it|these|those) (?:a )?(?:good|bad|ok|okay|fine|normal|healthy|worrying|dangerous|problem|a problem)(?: or (?:good|bad|not))?(?: (?:for|to) (?:me|us|nq|my accounts?|my trades?|trading|the bots?))?$/.exec(t)) || (m = /^(?:should|do) i (?:need to |have to )?worry(?: about (that|this|it|these))?$/.exec(t))) return `is ${m[1] || 'that'} good or bad`;
  if (/^(?:one|1) (?:page |dashboard |hub )?back$|^back (?:one|1)(?: page| dashboard| hub)?$/.test(t)) return 'previous page';
  if (/^(?:the )?next (?:one|page|hub|dashboard)$/.test(t)) return t;
  if ((m = /^lit (it|that|this) up$/.exec(t))) return `light ${m[1]} up`;
  return text;
}
/** -> where | when | says | changed | top | count | mean | show | press | switch | fill | room | front | controls | value | part | shut | again */
export function want(text) {
  let t = core(text), m, fresh = false; if (!t || t.length > 110) return null; const is = (r) => (m = r.exec(t));
  if (/^(?:dont|do not|never|stop|not)\b/.test(t)) return null;
  const here = HERE.test(t), q0 = t.replace(HERE, '').trim();
  if (is(/^(?:where (?:am i|are we)|(?:what|which) (?:page|screen|dashboard|hub) (?:is this|am i (?:on|in|at)|are we on)|(?:what|which) room (?:is this|am i in))(?: (?:right )?now)?$/)) return { k: 'where' };
  if (is(/^(?:what|which)(?: (?:other|else))?(?: (?:pages|dashboards|hubs))? (?:is|are|else is|else are) (?:there )?in (?:this|the) room$|^(?:show|list|give) me (?:the |all )?(?:other )?(?:pages|dashboards|hubs) (?:in|of) (?:this|the) room$|^whats in this room$|^what else (?:is there|is here|do you have|have you got|can i see|is in here)$/)) return { k: 'room', by: 0 };
  if (is(new RegExp(`^(?:when|what time|what day|as of when|how long ago)(?: (?:is|was|are|were|did))? ?${THIS}?${KINDS}(?: (?:all|last))?(?: (?:from|updated?|made|written|built|refreshed|taken|posted|measured|change|valid|for))*$`)) && t.split(' ').length > 2) return { k: 'when' };
  if (is(new RegExp(`^how (?:old|fresh|recent|new|current|stale|up to date|live) (?:is|are) ${THIS}${KINDS}$`)) || is(new RegExp(`^(?:is|are) ${THIS}${KINDS} (?:all )?(?:still )?(?:live|fresh|current|up to date|recent|real time|todays?|from today)(?: data| numbers?)?$`)) && (fresh = true) || is(new RegExp(`^(?:is|are) ${THIS}${KINDS} (?:all )?(?:still )?(?:old|stale|outdated|out of date|from yesterday)(?: data| numbers?)?$`)) || is(/^(?:last|latest) (?:update|updated|refresh)$/)) return fresh ? { k: 'when', fresh } : { k: 'when' };
  if (is(new RegExp(`^(?:what does|whats|what is) ${THIS}${KINDS} (?:say|saying|tell me|telling me|trying to (?:say|tell me)|show|showing)$`)) || is(/^(?:(?:sum|summari[sz]e)(?: (?:this|it|that|the page|this page))?(?: up)?(?: (?:this|it))?|(?:(?:give|tell) me )?(?:the |a )?(?:quick |short )?(?:short version|gist|summary|tldr|tl dr|takeaway|main (?:point|thing)|bottom line|highlights|rundown)(?: of (?:this|it|that)(?: page)?)?|what(?:s| is) (?:the )?(?:main (?:point|thing)|important|interesting|point|takeaway|gist|bottom line|story)|what (?:matters|counts|stands out|should i (?:know|notice|look at)))$/.test(q0) ? /^/ : /$^/)) return { k: 'says' };
  if (is(/^(?:what (?:can|could|may) i (press|tap|click|open|change|set|choose|pick|switch|read|see|visit)|what (?:buttons|tabs|switches|options|controls|links) (?:are there|do i have|are|is)|(?:show|list|tell) me (?:the |all |all the )?(buttons|tabs|switches|options|controls|links))$/.test(q0) ? /^what (?:can|could|may) i (\w+)|(buttons|tabs|switches|options|controls|links)/ : /$^/)) return { k: 'controls', of: /open|read|see|visit|links/.test(m[1] || m[2]) ? 'links' : /change|set|switch|option|control/.test(m[1] || m[2]) ? 'switches' : 'buttons' };
  if (is(/^(?:(?:go to|open|show me|take me to|bring up|move to|on to) )?(?:the )?(next|following|previous|prior) (?:page|dashboard|hub|screen|board|app|view)$|^(?:(?:go to|open|show me|take me to) )?(?:another|one more|a different) (?:page|dashboard|hub|one)$|^(?:(?:go |move )?(?:one )?(page|dashboard|hub) (?:before|back))$|^(?:go )?(?:back|to) (?:a|one|the last|the previous) (?:dashboard|hub)$/)) return { k: 'room', by: /previous|prior|before|back/.test(t) ? -1 : 1 };
  if (is(/^(?:go |take me |bring me |back )*(?:to )?(?:the )?(?:front page|main page|all (?:the )?(?:hubs|dashboards)|overview|(?:front|start|main page) of (?:this|the) room)$/)) return { k: 'front' };
  if (is(/^go home$|^(?:go|take me|back|bring me) to (?:the )?(?:home ?page|home screen|start page)$/)) return { k: 'home' };
  if (is(/^(?:close|shut|fold|collapse|hide|put away) (?:that|it|this|them|everything|all)(?: again| up)?$|^(?:fold|close) (?:that|it|this) (?:back )?(?:up|down)$/)) return { k: 'shut' };
  if (is(/^(?:(?:show|light up|point|highlight|find)(?: me| to| out)?(?: (?:it|that|this|where|where (?:it|that) is|the spot|that number|that one))|light (?:it|that|this) up|where (?:is|was|are) (?:it|that|this|that one|that number|they|those)|wheres (?:it|that)|take me (?:to it|there)|show me|scroll to it|go (?:to it|there))$/)) return { k: 'again' };
  if (is(/^(?:(?:what|whats|which|show me|read me|tell me|open)(?: (?:is|was|are|one is))?(?: the)? )?(?:the )?(newest|latest|most recent|last|oldest|first) (entry|thing|event|notice|alert|item|one|post|message|update|line|row|news|headline|story|note|trade)(?: (?:that )?happened)?$/.test(q0) && !/^(?:last|first|latest) update$/.test(q0) ? /(newest|latest|most recent|last|oldest|first) (\w+)/ : /$^/)) return { k: 'newest', old: /oldest|first/.test(m[1]), q: m[2], here, show: /^(?:show|open)/.test(t) };
  /* the biggest ... , which ... has the least ... */
  if (is(new RegExp(`^(?:(?:what|which|whats|who|whos|where|wheres|show me|find|find me|tell me|give me|point to|highlight|light up|read me|say|name)(?: (?:is|was|are|were|one|ones))*(?: the| my| our)?|the) (${SUP})(?: (.{2,50}))?$`)) || is(new RegExp(`^(${SUP}) (.{2,40})$`))) {
    const s = m[1], of = (m[2] || '').replace(HERE, '').trim(), sh = /^(?:show|find|point|highlight|light|where)/.test(t); if (!/^(?:important|recent|way|time|likely)\b/.test(of)) return { k: 'top', way: LOSE.test(of) ? (way(s) > 0 ? -1 : 1) : way(s), of: of.replace(/^(?:of )?(?:the |my |all |single )*/, ''), among: '', here, show: sh, second: /^second/.test(s) };
  }
  if (is(new RegExp(`^(?:what|which|who|whose)(?: (.{2,24}?))?(?: of (?:them|these|my \\w+))? (?:has|had|have|is|was|made|lost|did|moved|pays|paid|earns?|earned|shows?|gets?|got|needs?|went|goes|scored|costs?)(?: the| my)? (${SUP})(?: (.{2,40}))?$`))) return { k: 'top', way: way(m[2]) * (/ (?:lost|costs?) /.test(t) ? -1 : 1), of: (m[3] || '').replace(HERE, '').trim(), among: m[1] || '', here, show: false };
  if (is(/^(?:how many|whats the number of|what is the number of|count|number of) (?:the )?(.{2,40}?)(?: (?:are there|are on here|is there|do i have|do we have|have i|did i|did we|were there|stand|are|is|have|has|were|was)(?: .{1,24})?)?$/)) return { k: 'count', q: m[1].replace(HERE, '').trim(), here };
  if (is(/^(?:what (?:does|do|did)) (?:the |a |an )?(.{2,44}?) (?:mean|means|stand for|measure|tell me)$|^(?:define|meaning of|whats the meaning of|what is meant by) (?:the |a |an )?(.{2,44})$/)) { const w = (m[1] || m[2]).replace(HERE, ''); if (!/^(?:this|that|it|these|those|all this|all that|this all)\b/.test(w)) return { k: 'mean', w, here }; }
  if (is(/^(?:read|tell|say|give)(?: me| out)*(?: aloud| out loud)? (?:the |my )?(.{2,40}?)(?: (?:part|section|bit|panel|card|box))(?: (?:to me|out loud|aloud|out))*$|^what does (?:the |my )?(.{2,40}?)(?: (?:part|section|bit|panel|card|box)) say$/)) return { k: 'part', q: m[1] || m[2] };
  if (is(new RegExp(`^(${VERB}) (?:the |my |this |that |all |all the )?(.{1,40})$`))) return { k: 'no', verb: m[1], q: m[2].replace(HERE, '') };
  /* switches and search fields */
  if (is(/^(?:turn|switch|flip|put) (on|off) (?:the |my )?(.{2,40})$|^(?:turn|switch|flip|put) (?:the |my )?(.{2,40}?) (on|off)$/)) return { k: 'switch', on: (m[1] || m[4]) === 'on', q: (m[2] || m[3]).replace(HERE, '') };
  if (is(/^(enable|disable|activate|deactivate|mute|unmute) (?:the |my )?(.{2,40})$/)) return { k: 'switch', on: /^(?:enable|activate|unmute)/.test(m[1]), q: m[2].replace(HERE, '') };
  if (is(/^(?:search|look|filter)(?: (?:here|this|it|this page|the page|the list|this list|in here))? (?:for|by|to) (?:the )?(.{1,40})$|^(?:type|put|enter|write) (.{1,40}?) (?:in|into|in to)(?: the| that| this)? (?:search|search box|search field|search bar|box|field|filter|bar)$|^search (.{2,40})$/)) return { k: 'fill', q: (m[1] || m[2] || m[3]).replace(HERE, '') };
  if (is(/^(?:press|tap|click|hit|push|touch|toggle|tick|check off|untick|uncheck)(?: on)? (?:the |that |this |my )?(.{1,44}?)$/)) return { k: 'press', q: m[1].replace(HERE, '').replace(/ (?:button|tab|switch|toggle|chip|option|filter|box|checkbox|link|icon|thing)$/, ''), sure: true };
  if (is(/^(?:open|expand|unfold|close|collapse|fold|hide|choose|select|pick|switch to|change to|set it to|change it to) (?:the |that |this |my )?(.{1,44}?)$/)) { const g = /^(?:open|switch to|change to) /.test(t), w = m[1].replace(HERE, ''), tail = / (?:button|tab|switch|toggle|chip|option|filter|box|checkbox|menu|section|part|view|list|details)$/.exec(w); return { k: 'press', q: tail && !/ (?:filter|menu|details|list)$/.test(tail[0]) ? w.slice(0, -tail[0].length) : w, sure: !!(tail || here), open: /^(?:open|expand|unfold)/.test(t), shut: /^(?:close|collapse|fold|hide)/.test(t), go: g }; }
  if (is(/^(?:(?:go to |show me )?(?:the )?)?(next|previous|prev|last|earlier|later) (month|day|week|year|quarter)$/)) return { k: 'press', q: `${/next|later/.test(m[1]) ? 'next' : 'previous'} ${m[2]}`, sure: false, soft: true };
  /* go there and light it up */
  if (is(/^(?:show|point (?:to|at|out)|highlight|light up|mark|circle|underline|find|locate|spot|where(?:s| is| are| was| do i (?:see|find)| can i (?:see|find)| does it say)|(?:scroll|jump|go|move|take me|bring me|get me)(?: (?:down|up|back|over))? to|look (?:for|at)|see|bring up|pull up|view)(?: me)?(?: (?:to|at|out|where))? (?:the |my |our |all |all the |all my |any |every |only |just )*(.{2,60}?)$/)) {
    let q = m[1].replace(/ (?:is|are|stand|stands)$/, '').replace(HERE, '').trim(); const part = PART.test(q); q = q.replace(PART, '').trim();
    if (!q || /^(?:me|it|that|this|you|a joke|something|anything|how|what|why|when|if|whether|top|bottom|end)\b/.test(q)) return null;
    return { k: 'show', q, sure: part ? 'part' : here || /^(?:highlight|light up|circle|underline|point|scroll|jump|where does it say)/.test(t) };
  }
  if (here && !/\b(?:weather|temperature|traffic|time is it|news|restaurants?|nearby)\b/.test(t) && is(/^(?:what|whats|how much|how high|how low|how big|how far|how long|how close|when|who|whos|which|is|are|does|do)\b/)) return { k: 'value', q: q0 };
  if (is(/^(?:what is|whats|how much is|how high is|how low is) (?:the |my )(.{3,40})$/)) return { k: 'value', q: m[1], soft: true };
  return null;
}

/* ---------------------------------------------------------------- words that fit */
const NUMW = { one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10', twelve: '12', twenty: '20', thirty: '30', ninety: '90', hundred: '100' };
const SAME = [['cost', 'fee', 'spending', 'expense', 'spent'], ['payout', 'paid', 'withdrawal'], ['picture', 'image', 'photo'], ['chart', 'graph'], ['todo', 'task'], ['goal', 'target'], ['bill', 'owed'], ['phone', 'iphone'], ['average', 'avg', 'mean'], ['percent', '%'], ['yesterday', 'previous'], ['statement', 'said'], ['profit', 'made', 'net', 'p&l', 'pnl'], ['loss', 'lost'], ['win', 'won', 'winner'], ['sound', 'noise', 'volume'], ['alert', 'notification', 'notice'], ['theme', 'look', 'dark'], ['drawdown', 'dd'], ['balance', 'bankroll', 'equity'], ['rate', 'yield'], ['customer', 'client'], ['tap', 'press']];
const TINY = new Set('a an the my our your of in on at to for is are was were be do does did and or it this that these those me i we you show tell say much many there here now just all any some with from by which what where when who how page screen right part section'.split(' '));
const stem = (w) => (w.length > 3 ? w.replace(/^taxes$/, 'tax').replace(/(?:ies)$/, 'y').replace(/(?:sses)$/, 'ss').replace(/([^s])s$/, '$1') : w).replace(/^(\w{4,})(?:ing|ed)$/, '$1');
export function words(s) {
  const t = plain(String(s).replace(/^(\d+) ?M$/, '$1month').replace(/(\d)[ -]?(?:d|days?)\b/gi, '$1day ').replace(/(\d)[ -]?(?:wk?|weeks?)\b/gi, '$1week ').replace(/(\d)[ -]?(?:mo|months?)\b/gi, '$1month ').replace(/(\d)[ -]?(?:y|yrs?|years?)\b/gi, '$1year ').replace(/(\d)[ -]?(?:min|minutes?)\b/gi, '$1min ')).replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|thirty|ninety) (day|week|month|year|min)s?\b/g, (_, a, b) => NUMW[a] + b);
  return t.split(/[ .]+/).filter((w) => w && !TINY.has(w)).map(stem);
}
const same = (a, b) => a === b || a.length > 3 && b.length > 3 && (a.startsWith(b) || b.startsWith(a)) && Math.abs(a.length - b.length) < 4 || SAME.some((g) => g.includes(a) && g.includes(b));
export function fit(q, text) {
  const a = Array.isArray(q) ? q : words(q), b = words(text); if (!a.length || !b.length) return 0;
  const hit = a.filter((w) => b.some((x) => same(w, x))).length; if (hit < a.length && (a.length < 3 || hit < a.length - 1)) return 0;
  return hit / a.length * (.55 + .45 * Math.min(1, a.length / b.length));
}

/* ---------------------------------------------------------------- what may be pressed */
export const LEAVE = /\b(?:approve|accept|agree|confirm|submit|transfer|deposit|request|claim|connect|real (?:bets?|money|orders?|trades?)|pair|authori[sz]e|allow|grant|import|restore|overwrite|resume|pause the bot|go live|live mode|enable trading|mark(?:ed)? (?:as )?paid|i paid|paid it|pay now|call now|dial|e ?mail it|share|apply|unsubscribe|subscribe|check ?out|purchase|order now|book|upgrade|wipe|forget|untick mine|sign ?in|log ?in|save key|archive|close (?:the )?(?:position|trade|account))\b/i;
const SWITCHY = /\b(?:bots?|atlas|zlarior|lit|strateg\w*|trad\w+|accounts?|payouts?|kalshi|broker|ninja\w*|keep ?alive|security|lock|passcode|backup|real|live|bets?|orders?|money|paper only|running)\b/i, HANDS = /^(?:pc|board|chrysos|kronos|oikos|kairos|chronos|helios|kratos|stoa|agency\/(?:ops|email|portal|social|reviews)|business\/(?:plan|decide)[^/]*)(?:\/|$)/;
/** '3M', '12D': a length of time on a chart's edge, no number of the page */
export const spanOf = (v) => /^\d{1,3}[DWMYH]$/i.test(String(v));
export const safeName = (n) => !DANGER.test(n) && !LEAVE.test(n);

/* ---------------------------------------------------------------- the value before this one, from the page's own file */
const DKEY = /^(?:d|date|day|dt|t|when|asof|month|week)$/i, isDay = (v) => typeof v === 'string' && /^20\d\d-\d\d(?:-\d\d)?/.test(v);
const close = (a, x) => { const dec = (String(x.value).replace(/[^\d.]/g, '').split('.')[1] || '').length, f = 10 ** dec, w = Math.abs(x.n), v = Math.abs(a); return [1, 100].some((k) => (k === 1 || x.unit === '%' && v <= 1.5) && Math.abs(Math.round(v * k * f) / f - w) < 1e-9); };
const like = (v, x) => { const dec = (String(x.value).replace(/[^\d.]/g, '').split('.')[1] || '').length, k = x.unit === '%' && Math.abs(v) <= 1.5 && Math.abs(x.n) > 1.5 ? 100 : 1, n = v * k, s = Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); return `${n < 0 ? '−' : /^\+/.test(x.value) ? '+' : ''}${/\$/.test(x.value) ? '$' : ''}${s}${(/\s?(?:%|R|bp|pts?|points?|bn)$/.exec(x.value) || [''])[0]}`; };
export function lastTwo(json, x, own) {
  if (!json || !isFinite(x.n) || String(x.value).replace(/\D/g, '').length < 2) return null; let best = null, seen = 0;
  const key = words(`${x.head || ''} ${x.label || ''}`), take = (name, a, b, d) => { if (typeof a !== 'number' || typeof b !== 'number' || !close(a, x)) return; const s = (words(String(name).replace(/([a-z])([A-Z0-9])/g, '$1 $2').replace(/_/g, ' ')).some((w) => key.some((k) => same(k, w) || k.startsWith(w) || w.startsWith(k.slice(0, 3)))) ? 2 : 0) + Math.min(3, String(x.value).replace(/\D/g, '').length - 1); if (!best || s > best.s) best = { s, was: b, day: d }; };
  (function walk(o, depth, names) {
    if (!o || typeof o !== 'object' || depth > 5 || seen++ > 4000) return;
    if (Array.isArray(o) && o.length > 2) {
      const L = o.slice(-1)[0], P = o.slice(-2)[0], F = o[0];
      if (Array.isArray(L) && Array.isArray(P) && isDay(L[0]) && isDay(P[0])) { const up = L[0] > F[0], a = up ? L : F, b = up ? P : o[1]; a.forEach((v, i) => i && take((names.cols || [])[i] || names.key, v, b[i], String(b[0]))); return; }
      if (L && !Array.isArray(L) && typeof L === 'object') { const k = Object.keys(L).find((z) => DKEY.test(z) && isDay(L[z])); if (k && isDay(F[k]) && isDay(P[k])) { const up = L[k] > F[k], a = up ? L : F, b = up ? P : o[1]; for (const z of Object.keys(a)) take(z, a[z], b[z], String(b[k])); return; } }
      return;
    }
    if (Array.isArray(o)) return; const cols = Array.isArray(o.cols) ? o.cols : null;
    const dk = Object.keys(o).find((z) => /^(?:d|dates?|days?|t)$/i.test(z) && Array.isArray(o[z]) && o[z].length > 2 && isDay(o[z][0]));
    if (dk) { const D = o[dk], up = D[D.length - 1] > D[0], i = up ? D.length - 1 : 0, j = up ? i - 1 : 1; for (const z of Object.keys(o)) if (Array.isArray(o[z]) && o[z].length === D.length) take(z, o[z][i], o[z][j], String(D[j])); }
    for (const z of Object.keys(o)) walk(o[z], depth + 1, { key: z, cols });
  })(json, 0, { key: '' });
  return best && best.s + (own && (String(x.value).replace(/\D/g, '').length > 2 || /[.]/.test(x.value)) ? 1.5 : 0) >= (own ? 2.5 : 3) ? { was: best.was, day: best.day.slice(0, 10), text: like(best.was, x) } : null;
}

/* ---------------------------------------------------------------- in the page */
const SKIPS = 'script,style,noscript,template,[data-private],[data-private-value],#jarvis-any,.hub-fallback,.oc-top,.thm-slot';
const CTRL = 'button,[role=button],[role=tab],[role=switch],[role=checkbox],[role=radio],[role=menuitemradio],summary,input[type=checkbox],input[type=radio],select,a[href]';
const LOOKS = { calendar: '[class*=pnlcal],[class*=calendar],[id*=calendar],[class$=cal],[class*="cal-"]', chart: 'figure,[class*=chart],canvas,svg[viewBox]', graph: 'figure,[class*=chart],canvas,svg[viewBox]', picture: 'canvas,img,svg[viewBox]', table: 'table,[role=table]', filter: '[class*=filter],[class*=chips],[role=tablist]', legend: '[class*=legend],[class*=lgd]', menu: 'nav', search: 'input[type=search],[role=searchbox]', map: '[class*=map],canvas' };
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches, wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const box = (e) => e.getBoundingClientRect(), seen = (e) => { const r = box(e); return r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden'; };
const text = (e, n) => one(e.innerText || e.textContent, n || 400);
const low1 = (s) => (/^[A-Z][a-z]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s);

export function createPage(o) {
  const D = o.doc, W = D.defaultView, main = () => D.querySelector('main') || D.body, P = () => o.page(), secret = () => P().p === 2, mine = () => !!P().p;
  let last = null, opened = null, turn = 0, cache = null;                       // the thing he was just told about, the part he had opened
  const vary = (...a) => a[turn++ % a.length];
  const reply = (t, x) => Object.assign({ text: t, links: [], from: 'this page', private: true }, x);

  /** the whole page as if everything were unfolded, read in one go: nothing is ever drawn that way */
  function unfolded(fn) {
    const undo = []; for (const d of D.querySelectorAll('details:not([open])')) { d.open = true; undo.push(() => { d.open = false; }); }
    const c = D.querySelector('.hub-card:not(.is-open)'); if (c && D.body.classList.contains('has-fold')) { c.classList.add('is-open'); undo.push(() => c.classList.remove('is-open')); }
    for (const p of D.querySelectorAll('[role=tabpanel][hidden]')) { p.hidden = false; undo.push(() => { p.hidden = true; }); }
    try { return fn(); } finally { undo.forEach((f) => f()); }
  }
  const nums = () => { if (cache && Date.now() - cache.t < 1500) return cache.l; const l = secret() ? [] : unfolded(() => N.numbers(D, { all: 1, max: 420 }).filter((x) => x.full && !HID.test(x.full + x.line) && !x.el.closest(SKIPS + ',nav,.hub-tags,[role=tab],[role=tablist]') && !(x.el.closest('button') && one(x.el.closest('button').textContent).length < 14) && !spanOf(x.value) && !/\d:\d\d:\d\d/.test(x.line) && !/^(?:name|date|clock)$/.test(x.kind) && !x.ord).map((x) => Object.assign(x, { size: parseFloat(getComputedStyle(x.el).fontSize) || 0 }))); cache = { t: Date.now(), l }; return l; };
  const cut = (t) => one(String(t).split(/ [·|] /)[0]).replace(/ ?\(\s*\)?$/, '').replace(/(\d)- (?=[a-z])/g, '$1-').replace(/[.]+$/, '').replace(/,? (?:of|in|to|at|for|from|with|and|by)$/, ''), title = () => { const h = D.querySelector('h1'); return [P().name, h ? one(h.textContent, 60) : ''].map((t) => t.toLowerCase()); };
  const say1 = (x) => { const l = cut(x.label); if (x.head && /^(?:\W*|bn|mn|m|k|pts?|points?|bps?|pct|usd|x|hours?|days?)$/i.test(l)) return x.head; const h = x.head && !x.prose && l.toLowerCase().indexOf(x.head.toLowerCase()) < 0 && !title().includes(x.head.toLowerCase()) ? x.head : ''; return h && l ? `${h}, ${l}` : l || h; };
  const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  /* the sentence a number stands in, or its caption */
  const quote = (x) => { const l = SENT(x.line).find((t) => t.includes(x.value)) || x.line; return one(l, 170); };
  const told = (x) => (x.prose ? `${x.value}, in “${quote(x).replace(/[.]$/, '')}”` : `${x.value}: ${say1(x)}`);
  const hold = (x) => { last = { el: x.el, x }; return x; };

  /* ---- rows with a day or a trade and money on them (calendars, bars, tables, lists) */
  const nice = (d) => (/^20\d\d-\d\d-\d\d/.test(d) ? new Date(d.slice(0, 10) + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }) : d);
  function rows() {
    return unfolded(() => {
      const L = []; for (const e of main().querySelectorAll('[aria-label],[title],td,li,tr,button,article,[class*=day],[class*=cell],[class*=row]')) {
        if (e.closest(SKIPS) || !seen(e)) continue; const t = one(e.getAttribute('aria-label') || e.getAttribute('title') || e.innerText || e.textContent, 170); if (t.length > 160 || t.split(' ').length > 22 && !e.matches('tr,button,[aria-label]') || HID.test(t) || !/\d/.test(t) || /\b(?:would have|could have|if taken|not taken|backtest)\b/i.test(t)) continue;
        const p = N.parse(t), m = p.filter((x) => /^(?:money|r|pct)$/.test(x.kind) && isFinite(x.n)), x = m.find((y) => /^[+\-−–]/.test(y.raw)) || m[0]; if (!x) continue;
        const d = p.find((y) => y.kind === 'date' && !/^(?:19|20)\d\d(?:-\d\d)?$|^[A-Z][a-z]+ 20\d\d$/.test(y.raw)), span = / (?:-|–|to) /.test(t) && p.filter((y) => y.kind === 'date').length > 1, wd = /\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:day|sday|nesday|rsday|urday)?\b/.exec(t), cell = !d && /day|cell/i.test(String(e.className)) && /^\d{1,2}\b/.exec(t); if (!d && !wd && !cell && !/\b(?:trade|long|short|won|lost)\b/i.test(t)) continue;
        L.push({ el: e, t, n: x.n, value: x.raw, kind: x.kind, span, day: d ? nice(d.raw) : wd ? wd[0] : cell ? 'the ' + cell[0] : '', trade: /\b(?:long|short|entry|exit|won|lost)\b|\b1 trade\b/i.test(t) });
      }
      return L.filter((a) => !L.some((b) => b !== a && a.el.contains(b.el)));
    });
  }

  /* ---- go there, light it up */
  function reveal(e) {                                                          // unfold what hides it; true = something opened
    let did = false; for (let d = e.closest('details:not([open])'); d; d = d.parentElement && d.parentElement.closest('details:not([open])')) { d.open = true; did = true; }
    const p = e.closest('[role=tabpanel][hidden]'), b = p && D.getElementById(p.getAttribute('aria-labelledby') || ''); if (b) { b.click(); did = true; }
    const c = e.closest('.hub-card:not(.is-open)'), m = c && c.querySelector('.hub-more'); if (c && m && box(m).height && !seen(e)) { m.click(); opened = m; did = true; }
    return did;
  }
  function glow(list, ms) {
    const lit = H.getAttribute('data-scheme') === 'light' ? '#6d28d9' : '#a95cff';
    list.slice(0, 60).forEach((e) => { const s = e.style, a = [s.outline, s.outlineOffset, s.boxShadow, s.borderRadius], r = getComputedStyle(e).borderRadius; s.outline = '2px solid ' + lit; s.outlineOffset = list.length > 3 ? '0px' : '3px'; if (!parseFloat(r)) s.borderRadius = '6px'; if (list.length < 4) s.boxShadow = '0 0 0 7px rgba(169,92,255,.2)'; setTimeout(() => { [s.outline, s.outlineOffset, s.boxShadow, s.borderRadius] = a; }, ms || 4200); });
  }
  const H = D.documentElement;
  async function light(list) {
    const e = list[0], y = W.scrollY, back = [() => W.scrollTo({ top: y, behavior: 'instant' })]; if (reveal(e)) { if (opened) { const m = opened; back.push(() => { if (m.getAttribute('aria-expanded') === 'true') m.click(); }); } await wait(calm() ? 60 : 330); }
    if (!seen(e)) { const u = e.closest('section,article,li,div'); if (u && seen(u)) list = [u]; }
    const g = list[0]; g.scrollIntoView({ block: box(g).height > W.innerHeight * .7 ? 'start' : 'center', inline: 'nearest', behavior: calm() ? 'instant' : 'smooth' }); glow(list); last = { el: g, x: last && last.x && last.el === g ? last.x : null };
    return () => back.forEach((f) => f());
  }

  /* ---- find it by his words: { els, name } */
  function spot(q0, sure) {
    const q = plain(q0), a = words(q); if (!a.length) return null; let m; const part = sure === 'part';
    if (!secret() && (m = /^(negative|red|losing|down|bad|lost|positive|green|winning|up|good|won) ?(day|trade|month|week|number|one|bet|account|session|hour|result)?s?$/.exec(q))) {
      const neg = /^(?:negative|red|losing|down|bad|lost)$/.test(m[1]), what = m[2] || 'number', R = rows().filter((r) => (neg ? r.n < 0 : r.n > 0) && (what !== 'day' || r.day && !r.span) && (what !== 'trade' || r.trade) && (what !== 'week' || r.span)); let L = R.map((r) => r.el), worst = R.slice().sort((x, y) => (neg ? x.n - y.n : y.n - x.n))[0];
      if (!L.length && /^(?:number|one|result|account|bet)$/.test(what)) { const X = nums().filter((x) => (neg ? x.n < 0 : x.n > 0 && /^\+/.test(x.value))); L = X.map((x) => x.el.closest('td,li') || x.el); worst = X.sort((x, y) => (neg ? x.n - y.n : y.n - x.n)).map((x) => ({ value: x.value, day: say1(x) }))[0]; }
      if (!L.length) return { els: [], none: `I see no ${m[1]} ${what}s on this page.`, noun: what };
      return { els: L, name: `${L.length} ${m[1]} ${what}${L.length > 1 ? 's' : ''}.${worst && L.length > 1 && !secret() ? ` The ${neg ? 'worst' : 'best'}: ${worst.day ? worst.day + ', ' : ''}${worst.value}.` : ''}`, count: L.length };
    }
    if (!secret() && /^(?:trades?|(?:trading )?days)$/.test(q)) { const R = rows().filter((z) => (/^trade/.test(q) ? z.trade : z.day && !z.span)); if (R.length > 1) return { els: R.map((z) => z.el), count: R.length, name: `${R.length} ${/^trade/.test(q) ? 'trades' : 'days'}, ${R.filter((z) => z.n > 0).length} up and ${R.filter((z) => z.n < 0).length} down.` }; }
    const L = [], add = (e, t, w) => { const f = fit(a, t) * (words(t).length > 8 ? (part ? .5 : .72) : 1); if (f) L.push({ e, t: one(t, 70), s: f + w, big: box(e).width * box(e).height }); };
    unfolded(() => {
      for (const e of main().querySelectorAll('h1,h2,h3,h4,h5,legend,summary,dt,th,figcaption,label,[class*=title],[class*=head],b,strong,button,a[href],td,li,p,span,small,canvas,svg,img,[aria-label]')) {
        if (e.closest(SKIPS) || e.parentElement && e.parentElement.closest('svg') || !seen(e) || e.closest('nav,.hub-tags')) continue; const tag = e.tagName, lab = e.getAttribute('aria-label') || e.getAttribute('alt') || '', t = one(e.textContent, 260);
        if (HID.test(t + lab) || !t && !lab || t.length > 240 && !lab) continue;
        const w = /^H[1-6]$/.test(tag) ? .5 : /^(?:SUMMARY|LEGEND|DT|TH|FIGCAPTION)$/.test(tag) ? .42 : e.matches('[class*=title],[class*=head]') ? .36 : /^(?:B|STRONG|LABEL|BUTTON)$/.test(tag) ? .25 : tag === 'LI' || tag === 'TD' ? .12 : .1;
        if (t && t.length <= 240) add(e, t, w); if (lab) add(e, lab, w - .05);
      }
      const k = a.find((w) => LOOKS[w]); if (k) { const rest = a.filter((w) => w !== k && !/^(?:p|l)$/.test(w)), big = [...main().querySelectorAll(LOOKS[k])].filter((e) => !e.closest(SKIPS) && seen(e) && (box(e).width > 130 && box(e).height > 40 || k === 'search')); for (const e of big) { const own = one((e.getAttribute('aria-label') || '') + ' ' + text((e.closest('section,article,figure,[class*=card]') || e), 200)); if (!rest.length || fit(rest, own)) { L.push({ e, t: k.charAt(0).toUpperCase() + k.slice(1), s: 1.02, big: 1 }); break; } } }
    });
    const thin = q.replace(/ (?:line|rule|number|info|stuff|thing|data|story|details?|row)s?$/, ''); if (!L.length && thin !== q) return spot(thin, sure); if (!L.length) return null; L.sort((x, y) => y.s - x.s || x.big - y.big); const b = L[0]; if (b.s < (sure ? .5 : .62)) return null; if (words(b.t).length > 8) b.t = one(SENT(b.e.textContent || '').find((z) => fit(a, z)) || b.t, 90);
    const wrap = /^(?:H[1-6]|SUMMARY|LEGEND|FIGCAPTION|DT|TH)$/.test(b.e.tagName) ? sect(b.e) : b.e.closest('li,tr,td') && box(b.e.closest('li,tr,td')).height < 180 ? b.e.closest('li,tr,td') : b.e;
    return { els: [wrap], name: b.t, s: b.s, head: b.e };
  }
  /* the part a heading stands over: its box, never the whole page */
  const sect = (h) => { const s = h.closest('details,section,article,figure,fieldset,[class*=card],[class*=panel]'); return s && s !== main() && !s.matches('.hub-card,.hub-sheet') && s.querySelectorAll('h2,h3').length < 3 ? s : h; };

  /* ---- the biggest, the least, which one has the most */
  function top(w) {
    const gen = /^(?:account|day|month|week|trade|session|year|hour|hub|market|stock|one|number|lead|bet|row|item|bot)s?$/, L0 = nums().filter((x) => isFinite(x.n) && x.kind !== 'price' || /number|value|figure/.test(w.of)), of = w.of.replace(/^(?:number|amount|share) of /, '');
    const day = /^(?:day|trade|month|week|session|loser|loss|winner|win|losing day|winning day|gain|drop)s?\b/.test(of || w.among) && !/of the week/.test(of);
    if (day) { const R = rows().filter((r) => (/trade/.test(of + w.among) ? r.trade : /week/.test(of + w.among) ? r.span : r.day && !r.span)); if (R.length > 1) { const k = R.filter((r) => r.kind === R[0].kind).sort((a, b) => (b.n - a.n) * w.way), x = k[w.second ? 1 : 0]; last = { el: x.el }; return { x, text: `${x.day || one(x.t, 40)}: ${x.value}.${k[1] && !w.second ? ` Next is ${k[1].day || one(k[1].t, 30)}, ${k[1].value}.` : ''}`, el: x.el }; } return null; }
    if (!of && !w.among || ANYNUM.test(of) || !of && gen.test(w.among) && w.here) {
      if (!L0.length) return null; if (L0.every((x) => x.prose && x.kind === 'count')) return { text: 'There are no figures to compare on this page, only words.' }; const Lx = L0.some((x) => !x.prose) ? L0.filter((x) => !x.prose) : L0, by = [['money', 'in dollars'], ['price', 'as a price'], ['pct', 'in percent'], ['count', 'as a plain count']].map(([k, t]) => { const l = Lx.filter((x) => x.kind === k && !/^(?:19|20)\d\d$/.test(x.value)).sort((a, b) => (b.n - a.n) * w.way); return l.length ? { x: l[0], t } : null; }).filter(Boolean); if (!by.length) return null;
      const f = by.length > 1 && by[0].t === 'in dollars' ? by[0] : by.slice().sort((a, b) => b.x.size - a.x.size)[0], rest = by.filter((b) => b !== f && !b.x.prose && words(say1(b.x)).length > 1 && (b.x.kind !== 'count' || b.x.size >= 20 && !/^0\d/.test(b.x.value) && !/calendar|\bday\b/i.test(say1(b.x)))).slice(0, 2); hold(f.x);
      return { x: f.x, el: f.x.el, text: `${told(f.x)}.${rest.length && !f.x.prose ? ' ' + rest.map((r) => `${cap(r.t)} it is ${r.x.value}, ${low1(say1(r.x))}.`).join(' ') : ''}` };
    }
    const want1 = words(of || w.among); let L = L0.filter((x) => fit(want1, `${x.label} ${x.prose ? '' : x.head}`) || want1.length === 1 && fit(want1, x.label)); if (!L.length) return null;
    const kinds = {}; L.forEach((x) => { kinds[x.kind] = (kinds[x.kind] || 0) + 1; }); const k = Object.keys(kinds).sort((a, b) => kinds[b] - kinds[a])[0]; L = L.filter((x) => x.kind === k).sort((a, b) => (b.n - a.n) * w.way);
    const many = new Set(L.map((x) => x.head)).size > 1, key = (x) => (x.prose ? x.line : many && x.head || x.label), uniq = []; L.forEach((x) => { if (!uniq.some((u) => key(u) === key(x))) uniq.push(x); }); const x = uniq[w.second ? 1 : 0]; if (!x || uniq.length < 2 && !w.here) return null; hold(x);
    const nm = (z) => (z.prose ? one(z.line, 90) : key(z)); return { x, el: x.el, text: x.prose ? `${one(x.line, 180)}` : `${nm(x)}: ${x.value}${x.label && x.label !== nm(x) ? ` (${low1(x.label)})` : ''}.${uniq[1] && !w.second && !uniq[1].prose ? ` Next is ${nm(uniq[1])}, ${uniq[1].value}.` : ''}` };
  }
  /* the newest line of a list that runs by time */
  function newest(w) {
    return unfolded(() => { const timed = (t) => /\b(?:ago|just now|today|yesterday|\d{1,2}:\d\d|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,? |(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d)/.test(t), L = [...main().querySelectorAll('li,article,tr,[class*=item],[class*=entry],[class*=row],[class*=event]')].filter((e) => { const t = text(e, 500); return seen(e) && !e.closest(SKIPS + ',nav,button') && t.length > 18 && t.length < 480 && timed(t) && !/\bin \d+ ?(?:d|h|m|min|days?|hours?|minutes?)\b/.test(t) && !HID.test(t); }), I = L.filter((e) => !L.some((z) => z !== e && z.contains(e)));
      if (I.length < 2) return null; const e = w.old ? I[I.length - 1] : I[0]; last = { el: e }; return { el: e, text: [...new Set(text(e, 480).split(/\n| {2,}/))].join(' ').slice(0, 320) }; });
  }
  function count(w) {
    const q = words(w.q); if (!q.length) return null; const s = spot(w.q); if (s && s.count) { last = { el: s.els[0], all: s.els }; return s.name; } if (s && s.none) return w.here ? s.none : null;
    const by = (z) => { if (!z.prose) return fit(q, cut(z.label)); const l = quote(z), i = l.indexOf(z.value), af = l.slice(i + z.value.length).split(/[,.;·]/)[0].trim().split(' ').slice(0, 4).join(' '); return fit(q, af) * .98; };
    const x = nums().filter((z) => /^(?:count|price)$/.test(z.kind) && z.n >= 0).map((z) => ({ z, f: by(z) })).filter((z) => z.f > .66).sort((a, b) => b.f - a.f || b.z.size - a.z.size)[0]; if (x) { const z = hold(x.z); return z.prose ? `${z.value}. ${/[.!?]$/.test(quote(z)) ? quote(z) : quote(z) + '.'}` : `${z.value}. ${cap(say1(z))}.`; }
    return unfolded(() => { const h = [...main().querySelectorAll('h1,h2,h3,summary')].filter((e) => seen(e) && !e.closest(SKIPS)).map((e) => ({ e, f: fit(q, e.textContent) })).filter((z) => z.f > .6).sort((a, b) => b.f - a.f)[0], b = h && sect(h.e); if (!b || b === h.e) return null; const l = [...b.querySelectorAll('li,tr,article')].filter((e) => seen(e) && !e.querySelector('th')); if (!l.length) return null; last = { el: b }; return `${l.length} under “${text(h.e, 50)}”.`; });
  }
  /* ---- a question about a value: the number whose own words carry the question */
  function value(w) {
    const q = words(w.q.replace(/^(?:what is|whats|what|how much|how high|how low|how big|how far|how close|how long|is|are|does|do)\b/, '').replace(/\b(?:does|do|did|have|has|had|got|get|there|left over|is|are|it)\b/g, ' ')); if (!q.length) return null;
    const L = nums().map((x) => ({ x, f: Math.max(fit(q, x.prose ? x.label : say1(x)), fit(q, x.label) * .98) })).filter((z) => z.f > (w.soft ? .86 : .6)).sort((a, b) => b.f - a.f || b.x.size - a.x.size); if (!L.length) return null; const x = hold(L[0].x);
    const more = L.slice(1).filter((z) => z.f > L[0].f - .05 && z.x.value !== x.value).slice(0, 3).map((z) => z.x); if (x.prose) return one(x.line, 220); return more.length ? [x, ...more].map((z) => `${say1(z)}: ${z.value}`).join('\n') : `${x.value}. ${say1(x).charAt(0).toUpperCase() + say1(x).slice(1)}.`;
  }

  /* ---- what the page says, in its own words */
  const SENT = (t) => (one(t).match(/[^.!?]+(?:[.!?](?=\s|$)|[.!?]\S[^.!?]*)*[.!?]?/g) || []).map((z) => z.trim()).filter(Boolean);
  function lines(max) {
    return unfolded(() => { const out = []; for (const e of main().querySelectorAll('.hub-one,[class*=lead],p,li,[role=status]')) { if (out.length >= max) break; if (e.closest(SKIPS + ',nav,form,button,details,[class*=src],footer') || !seen(e) || e.querySelector('p,li')) continue; if (e.matches('.hub-big,.hub-kick,.hub-hint,.hub-stats li') || e.closest('.hub-big')) continue; const b0 = e.firstElementChild, k = b0 && /^(?:B|STRONG)$/.test(b0.tagName) && text(e).startsWith(text(b0)) && !/[.:!?]$/.test(b0.textContent.trim()) && /^[A-Z]/.test(text(e).slice(text(b0).length).trim()) ? text(b0, 60) : '', t = k ? `${k}: ${text(e, 320).slice(k.length).trim()}` : text(e, 320); if (t.length < 28 || t.split(' ').length < 6 || HID.test(t) || /^(?:tap|drag|swipe|press|hold|source|sources|data:)\b/i.test(t) || out.some((z) => z.includes(t) || t.includes(z))) continue; out.push(t); } return out; });
  }
  function gist() {
    if (secret()) return null; const L = lines(6).slice(0, 3).map((t) => SENT(t).slice(0, 2).join(' ').trim()), big = nums().filter((x) => x.size >= 20 && !x.prose && say1(x) && (x.kind !== 'count' || words(say1(x)).length > 1)).sort((a, b) => b.size - a.size).slice(0, 3);
    return { lines: L.map((t) => (/[.!?]$/.test(t) ? t : t + '.')), big: big.filter((x) => !L.some((l) => l.includes(x.value))).map((x) => `${cap(say1(x))}: ${x.value}`) };
  }
  function part(q) {
    const s = spot(q, true); if (!s || !s.els || !s.els[0]) return null; const e = s.head ? sect(s.head) : s.els[0]; last = { el: e }; let b = e; if (b === s.head) b = s.head.parentElement; const t = unfolded(() => { const l = []; for (const z of b.querySelectorAll('h2,h3,h4,p,li,dt,dd,td,figcaption')) { if (z.closest('button,form,' + SKIPS) || !seen(z) || z.querySelector('p,li')) continue; const x = text(z, 300); if (x.length > 2 && !l.includes(x)) l.push(/[.!?:]$/.test(x) ? x : x + '.'); if (l.join(' ').length > 900) break; } return l.join(' '); });
    return t || text(b, 600);
  }

  /* ---- how old it is: the files this page read, matched with the numbers that stand on it */
  async function age(w) {
    if (secret()) return reply('I keep no dates of this page. What stands here is what you typed on this phone.');
    const F = (await S.files(o.root).catch(() => [])) || [], X = nums().slice().sort((a, b) => b.size - a.size).slice(0, 14), tally = {}, me = P().id.split('/').pop().replace('.html', '');
    for (const f of F) { if (/^business\/accounts/.test(f.file) && !/^business/.test(P().id)) continue; let n = f.file.split('/').pop().replace('.json', '') === me ? 6 : 0; const ts = []; for (const x of X) { const h = S.seek(f.json, x); if (h && h.score >= 3.5) { n += 1; const z = S.stamp(f.json, null, h.path); if (z) ts.push(z); } } const t = ts.sort((a, b) => ts.filter((z) => z === b).length - ts.filter((z) => z === a).length || a - b)[0] || S.stamp(f.json, f.h) || asof(f.json); if (n && t && t < Date.now() + 36e5) tally[f.file] = { n, t, day: dayOnly(f.json) }; }
    const L = Object.entries(tally).sort((a, b) => b[1].n - a[1].n).slice(0, 2).filter((z, i, A) => !i || z[1].n >= 2 && Math.abs(z[1].t - A[0][1].t) > 864e5), wr = written();
    const ago = (t) => { const h = (Date.now() - t) / 36e5; return h < 1.5 ? `${Math.max(1, Math.round(h * 60))} minutes ago` : h < 36 ? `${Math.round(h)} hours ago` : `${Math.round(h / 24)} days ago`; }, at = (z) => (z.day ? new Date(z.t).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'long', month: 'long', day: 'numeric' }) : S.when(z.t, Date.now()).t);
    if (!L.length && wr) return reply(`The page says: “${wr}”`);
    if (!L.length) { const B = F.filter((f) => !/pc_off|trading_state|status_feed|apps\.json|rooms|crawler|wall|search/.test(f.file)).map((f) => ({ f, t: S.stamp(f.json) || asof(f.json), day: dayOnly(f.json) })).filter((x) => x.t && x.t < Date.now() + 36e5).slice(0, 2); return B.length ? reply(`No date is written here. Behind this page: ${B.map((x) => `${S.plain(x.f.file)}, from ${at(x)}`).join('; ')}.`) : reply('The page does not say, and none of the files it read carries a date.'); }
    const [f, z] = L[0], old = (Date.now() - z.t) / 864e5; return reply(`${w && w.fresh ? (old < .06 ? 'Yes, as good as. ' : old < .6 ? 'Not live. ' : 'No. ') : ''}${vary('These are from', 'The numbers here are from', 'They date from')} ${at(z)}, ${ago(z.t)}.${L[1] ? ` Some come from ${S.plain(L[1][0])}, and that is from ${at(L[1][1])}, ${ago(L[1][1].t)}.` : ''}${old > 3 && /board|status/.test(f) ? ' The PC has not reported since, so they stand still until it does.' : ''}${wr && !L[1] && !/[“”]/.test(wr) && wr.length < 90 ? ` On the page: “${wr}”` : ''}`, { from: S.plain(f).replace(/^the /, '') });
  }
  const asof = (j) => { const k = Object.keys(j || {}).find((z) => /^(?:as_?of|built|generated|updated|data_day)/i.test(z) && /^20\d\d-\d\d-\d\d/.test(j[z])); return k ? S.stamp({ asof: j[k] }) : null; };
  const dayOnly = (j) => ['asof', 'as_of', 'asof_et', 'updated', 'date'].some((k) => typeof j[k] === 'string' && /^\d{4}-\d\d-\d\d$/.test(j[k]));
  const written = () => unfolded(() => { for (const e of main().querySelectorAll('p,span,small,time,[class*=asof],[class*=fresh],[class*=src]')) { if (e.closest(SKIPS) || !seen(e)) continue; const t = text(e, 200), m = /(?:^|[.·] ?)((?:numbers? (?:from|to)|updated|as of|data (?:to|until|from)|(?:last|from the last) (?:post|pc report|update|report|checked|heard)|from the pc)\b[^.·]{4,80})/i.exec(t); if (m && /\d/.test(m[1])) return one(m[1], 90); } return ''; });

  /* ---- what moved: the page's own files hold the days before */
  async function changed() {
    if (secret()) return null; const F = (await S.files(o.root).catch(() => [])) || [], out = [], me = P().id.split('/').pop().replace('.html', '.json'); let day = '';
    for (const x of nums().filter((z) => !z.prose).sort((a, b) => b.size - a.size).slice(0, 30)) { let b = null; for (const f of F) { if (/board|wall|search|crawler/.test(f.file)) continue; const r = lastTwo(f.json, x, f.file.split('/').pop() === me); if (r) { b = r; break; } } if (!b || out.some((z) => z.k === say1(x) || z.now === x.value)) continue; day = day || b.day; out.push({ k: say1(x), now: x.value, was: b.text, day: b.day, x }); if (out.length > 5) break; }
    if (!out.length) return null; const mv = out.filter((z) => z.was !== z.now), st = out.length - mv.length;
    if (!mv.length) return { text: `${out.map((z) => z.k).slice(0, 3).join(', ')}: the same as on ${nice(day)}.` }; hold(mv[0].x);
    return { text: `Against ${nice(mv[0].day)}:\n${mv.map((z) => `${z.k}: ${z.now}, was ${z.was}`).join('\n')}${st ? `\n${st === 1 ? 'One other number did' : st + ' others did'} not move.` : ''}` };
  }

  /* ---- the chart he looks at: what is written on it, what it shows now */
  function chart(x) {
    if (secret()) return null; const mid = W.innerHeight / 2, far = (e) => Math.abs(box(e).top + box(e).height / 2 - mid), L = [...D.querySelectorAll('[role=img][aria-label],canvas[aria-label],svg[aria-label],figure')].filter((e) => !e.closest('#jarvis-any,nav,button,a') && (box(e).width > 150 && box(e).height > 60 || e.id === 'hubGl')).sort((a, b) => far(a) - far(b)), e = L[0];
    const lab = (x && x.words) || (e && one(e.getAttribute('aria-label') || text(e.querySelector('figcaption') || e, 300), 300)) || '', c = (x && x.box) || (e && e.closest('figure,section,article,[class*=card]')) || null, g = gist(), near = c && c !== main() ? nums().filter((z) => c.contains(z.el) && !z.prose && (z.kind !== 'count' || words(say1(z)).length > 1)).sort((a, b) => b.size - a.size).slice(0, 4) : [], dot = (t) => (t && !/[.!?]$/.test(t) ? t + '.' : t);
    if (!e && !x) return g && g.lines.length ? reply(`There is no chart on this page. In words it says: ${g.lines[0]}`) : null; const head = x && x.title ? x.title : ''; if (!lab && !head && !near.length && !(g && g.lines.length)) return null; if (!lab && !head && !near.length) return reply(`No chart with words on it is in view. The page says: ${g.lines[0] || g.big[0] + '.'}`); if (e) last = { el: e };
    return reply([head ? dot(head) : '', dot(lab), near.length ? near.map((z) => `${cap(say1(z))}: ${z.value}`).join('\n') : g && g.lines[0] ? `Right now: ${g.lines[0]}` : ''].filter((t, i, A) => t && A.indexOf(t) === i).join('\n\n'), { chips: ['How old are these numbers?'] });
  }

  /* ---- buttons, tabs, switches */
  const names = (e) => { const l = [], add = (t) => { const x = one(t, 80); if (x && !l.includes(x)) l.push(x); }; add(e.getAttribute('aria-label')); const lb = e.labels && e.labels[0]; if (lb) { const b = lb.querySelector('b,strong'); add(b && b.textContent); add((lb.innerText || lb.textContent).split('\n')[0]); } if (!/^(?:INPUT|SELECT)$/.test(e.tagName)) { const b = e.querySelector('b,strong,h2,h3,[class*=title],[class*=name]'); add(b && b.textContent); add((e.innerText || e.textContent || '').split('\n')[0]); if (one(e.textContent).length < 60) add(e.textContent); } add(e.title); return l; };
  const cname = (e) => { const l = names(e); return one(tidy(l.find((x) => x.length < 34) || l[0] || ''), 44); }, tidy = (s) => s.replace(/\s*[·|]\s.*$/, '').replace(/^[+›‹▸▾\s]+|[›▸▾\s]+$/g, '');
  const controls = () => unfolded(() => [...D.querySelectorAll(CTRL)].filter((e) => !e.closest('#jarvis-any,.tabbar,.thm-slot,.oc-top,.hub-ask,.hub-star,[data-private]') && !/^theme/i.test(e.className) && (seen(e) || e.labels && e.labels[0] && seen(e.labels[0])) && names(e).length && !HID.test(names(e).join(' '))));
  const own = (a) => { try { const u = new URL(a.href, W.location.href); return u.origin === W.location.origin && !a.hasAttribute('download') && /^https?:$/.test(u.protocol) && !a.target; } catch (_) { return false; } };
  const onOff = (e) => e.matches('input[type=checkbox],[role=switch],[role=checkbox]'), state = (e) => (e.matches('input') ? e.checked : e.getAttribute('aria-checked') === 'true' || e.getAttribute('aria-pressed') === 'true');
  function pick(q, only) {
    const a = words(q); if (!a.length && !q) return null; const L = controls().filter((e) => !only || only(e)).map((e) => { let s = 0; const l = names(e); l.forEach((n, i) => { const p = plain(n); s = Math.max(s, p === q ? 2 : p.split(' ').slice(0, q.split(' ').length).join(' ') === q ? 1.3 : (a.length ? fit(a, n) : 0) - i * .01); }); if (s < .69) s = 0; if (e.tagName === 'A' && s < .95) s = 0; return { e, s: s + (e.tagName === 'A' ? 0 : .06) + (seen(e) ? .04 : 0), n: cname(e) }; }).filter((z) => z.s > .6).sort((x, y) => y.s - x.s);
    if (!L.length) return null; const t = L.filter((z) => z.s > L[0].s - .03 && z.n !== L[0].n); const lit = a.every((w) => names(L[0].e).some((n) => words(n).some((x) => x === w || x.length > 2 && w.length > 2 && (x.startsWith(w) || w.startsWith(x))))); return { e: L[0].e, n: L[0].n, s: L[0].s, lit, more: t.slice(0, 3).map((z) => z.n) };
  }
  /** why this one stays with his finger; '' = it may be pressed */
  function risk(e) {
    const n = names(e).join(' '), f = e.form, near = e.closest('dialog,[role=dialog],[role=alertdialog],form');
    if (DANGER.test(n) || LEAVE.test(n)) return vary(`“${cname(e)}” does something I may not do for you. That one stays with your finger.`, `I leave “${cname(e)}” alone: it changes more than what you see.`);
    if (HANDS.test(o.path) && e.tagName !== 'A' && !e.matches('[role=tab],summary')) return 'The buttons on this page decide real things, so I only press its tabs. The rest is yours.';
    if (f && e.type === 'submit' && !/search|filter|find/i.test(f.getAttribute('role') + f.id + f.className) && !f.querySelector('input[type=search]')) return `“${cname(e)}” sends a form. You press that one.`;
    if (onOff(e) && SWITCHY.test(n)) return `“${cname(e)}” is a switch of your bots, accounts or security. I do not touch those.`;
    if (near && /^(?:yes|ok|okay|go|go ahead|continue|next|done|save|send it)$/i.test(cname(e)) && (DANGER.test(text(near, 600)) || LEAVE.test(text(near, 600)))) return 'That button answers a question only you should answer.';
    if (e.disabled || e.getAttribute('aria-disabled') === 'true') return `“${cname(e)}” is there, but it is switched off at the moment.`;
    return '';
  }
  async function press(e, n, on) {
    const y = W.scrollY, hid = !seen(e) && !(e.labels && e.labels[0] && seen(e.labels[0])), up = () => W.scrollTo({ top: y, behavior: 'instant' }); if (hid && reveal(e)) await wait(calm() ? 60 : 330);
    if (e.tagName === 'A') { const u = new URL(e.href); if (u.pathname === W.location.pathname && u.search === W.location.search && u.hash) { e.click(); return { text: `${n}.`, back: () => W.history.back() }; } return { text: `Opening ${n}.`, href: e.href, leave: () => W.location.assign(e.href) }; }
    const see = e.labels && e.labels[0] && !seen(e) ? e.labels[0] : e; if (box(see).top < 60 || box(see).bottom > W.innerHeight - 40) see.scrollIntoView({ block: 'center', behavior: calm() ? 'instant' : 'smooth' }); glow([see], 1500);
    if (e.tagName === 'SUMMARY') { const d = e.parentElement, was = d.open; d.open = on == null ? !was : on; opened = d.open ? e : null; return { text: d.open ? vary(`${n}: open.`, `There it is: ${n}.`) : `${n} is folded.`, back: () => { d.open = was; up(); } }; }
    if (onOff(e)) { const was = state(e); if (on != null && was === on) return { text: `${n} is ${on ? 'on' : 'off'} already.` }; e.click(); const now = state(e); return { text: now === was ? `I pressed ${n}, but it did not move.` : `${n} is ${now ? 'on' : 'off'} now.`, back: now === was ? null : () => e.click() }; }
    const exp = e.getAttribute('aria-expanded'), grp = e.closest('[role=tablist],[role=group],[role=radiogroup],[class*=chips],[class*=seg],[class*=tabs]'), sel = (z) => z.getAttribute('aria-selected') === 'true' || z.getAttribute('aria-pressed') === 'true' || z.getAttribute('aria-checked') === 'true' || z.checked === true, was = grp && [...grp.querySelectorAll(CTRL)].find(sel), txt = e.textContent;
    if (on === true && exp === 'true' || on === false && exp === 'false') return { text: `${n} is ${on ? 'open' : 'closed'} already.` };
    e.click(); await wait(30); const e2 = e.getAttribute('aria-expanded');
    if (exp != null) { opened = e2 === 'true' ? e : null; return { text: e2 === 'true' ? (/^(?:more|menu|details?|show more)$/i.test(n) ? vary('Here is the rest.', 'Opened.', 'There is the rest of it.') : vary(`${n}: open.`, 'Opened.', `There: ${n}.`)) : 'Closed again.', back: () => e.click() }; }
    if (was && was !== e) return { text: `${n}.`, back: () => was.click() }; if (!was) { const d = [...D.querySelectorAll('dialog[open],[role=dialog]')].find((z) => seen(z)); if (d) opened = d; }
    return { text: sel(e) ? `${n}: on.` : txt !== e.textContent && seen(e) ? `Done. It says “${cname(e)}” now.` : vary(`${n}.`, `Done: ${low1(n)}.`) };
  }
  function choose(q) {                                                          // an entry of a drop-down
    for (const s of controls().filter((e) => e.tagName === 'SELECT' && !e.disabled)) { const i = [...s.options].findIndex((z) => !z.disabled && (plain(z.text) === q || fit(q, z.text) > .8)); if (i >= 0 && safeName(s.options[i].text) && !SWITCHY.test(names(s).join(' '))) return { s, i }; } return null;
  }
  const field = () => unfolded(() => [...D.querySelectorAll('input[type=search],[role=searchbox],input[placeholder*="earch" i],input[placeholder*="ilter" i],input[id*="search" i],input[id*="find" i]')].filter((e) => seen(e) && !e.closest('#jarvis-any,[data-private]') && !/password|email|tel/.test(e.type))[0] || null);
  async function fill(f, v) { const was = f.value, set = (x) => { f.value = x; f.dispatchEvent(new Event('input', { bubbles: true })); f.dispatchEvent(new Event('change', { bubbles: true })); }; if (reveal(f)) await wait(calm() ? 60 : 330); set(v); f.scrollIntoView({ block: 'start', behavior: 'instant' }); W.scrollBy(0, -90); glow([f], 1600); await wait(260); const l = D.getElementById(f.getAttribute('aria-controls') || '') || (f.closest('section,article,main,[role=dialog]') || main()).querySelector('[aria-live],ul,[class*=result],[class*=hits]'), s = l && seen(l) && l.matches('[aria-live]') ? text(l, 90) : ''; return { text: `Searched for “${v}”.${s && !mine() ? ' ' + s : ''}`, back: () => set(was) }; }

  /* ---- the room: which page is before and after */
  function room() {
    const R = o.rooms() || [], id = P().id, hash = W.location.hash, all = R.map((r) => ({ name: r.name, l: r.items.map((i) => { const u = new URL(i.href, o.root + 'renaissance/'), p = u.href.slice(o.root.length).split(/[?#]/)[0].replace(/index\.html$/, ''); return { t: i.t, d: i.d, href: u.href, p, hash: u.hash, q: u.search }; }).filter((x) => x.p === id || !o.never(x.p)) }));
    for (const r of all) { let i = r.l.findIndex((x) => x.p === id && (x.hash ? x.hash === hash : true) && (!x.q || x.q === W.location.search)); if (i < 0) i = r.l.findIndex((x) => x.p === id); if (i >= 0) return { name: r.name, l: r.l, i }; } return { name: '', l: all[0] ? all[0].l : [], i: -1 };
  }
  function step(by) {
    const a = D.querySelector(by > 0 ? '.hub-next[href]' : '.hub-prev[href]'); if (a && seen(a) && own(a)) return { t: one(a.getAttribute('title') || a.textContent, 40), href: a.href };
    const r = room(); if (!r.l.length) return null; const i = r.i < 0 ? 0 : (r.i + by + r.l.length) % r.l.length, x = r.l[i]; return x && x.p !== P().id || x && x.hash ? { t: x.t, href: x.href, name: r.name, i, n: r.l.length } : null;
  }
  const goTo = (x, t) => ({ go: () => ({ text: t || `${x.t}.`, href: x.href, leave: () => W.location.assign(x.href) }) });
  const elsewhere = (q) => { const a = words(q), id = P().id; if (!a.length) return []; const L = []; (o.rooms() || []).forEach((r) => r.items.forEach((i) => { const u = new URL(i.href, o.root + 'renaissance/'), p = u.href.slice(o.root.length).split(/[?#]/)[0].replace(/index\.html$/, ''), s = Math.max(fit(a, i.t) * 1.1, fit(a, i.d)); if (s > .55 && p !== id) L.push({ href: u.href, label: i.t, s, d: i.d }); })); return L.sort((x, y) => y.s - x.s).slice(0, 2); };
  const notHere = (q) => { const e = elsewhere(q); return { tell: reply(`${vary(`There is no “${q}” on this page.`, `I do not see “${q}” here.`)}${e.length ? ` ${e[0].label} has it: ${low1(e[0].d)}.` : ''}`, { links: e.map(({ href, label }) => ({ href, label })), from: '' }) }; };

  return {
    /** something to DO on the page for this sentence, or null. c = what anywhere-do.js understood; foreign = the words are not his own (a chip an AI wrote): nothing is pressed or filled then */
    plan(s, c, foreign) {
      const w = want(s), k = w && w.k; cache = null;
      if (c && c.do === 'step' && !c.items && !/\b(?:card|item|section|part|story|trade|account|lead)\b/.test(plain(s))) { const x = step(c.by); return x ? goTo(x, `${c.by > 0 ? 'Next' : 'Before this'}: ${x.t}.`) : null; }
      if (c && c.do === 'back' && !(W.navigation ? W.navigation.canGoBack : W.history.length > 1 && D.referrer)) { const r = room(), x = r.l[0]; if (x && x.p !== P().id) return goTo(x, `Nothing before this page. Here is ${x.t}.`); return goTo({ href: o.root + 'renaissance/home.html' }, 'Nothing before this page. Here is Home.'); }
      if (c && c.do === 'scroll' && D.querySelector('.hub-card .hub-more')) { const card = D.querySelector('.hub-card'), m = card.querySelector('.hub-more'); if (box(m).height && H.scrollHeight <= W.innerHeight + 8) return { go: async () => { const y = card.scrollTop; let did = false; if (m.getAttribute('aria-expanded') !== 'true') { if (c.to === 'top' || c.by < 0) return { text: 'This is the top.' }; m.click(); opened = m; did = true; await wait(calm() ? 60 : 330); } const max = card.scrollHeight - card.clientHeight; card.scrollTo({ top: c.to === 'top' ? 0 : c.to === 'bottom' ? max : did && !c.to ? 0 : y + c.by * card.clientHeight * (c.bit ? .35 : .8), behavior: calm() ? 'instant' : 'smooth' }); return { text: c.to === 'bottom' ? 'That is the end of it.' : did ? 'Here is the rest.' : '', back: () => { if (did) m.click(); else card.scrollTop = y; } }; } }; }
      if (c && c.do === 'unfold' && (D.querySelector('.hub-more[aria-expanded=false]') || ![...D.querySelectorAll('details:not([open])')].some(seen))) { const b = pick('more') || pick('details'); if (b && !foreign && !risk(b.e)) return { go: () => press(b.e, b.n, true) }; }
      if (c && /^(?:filter|find)$/.test(c.do) && c.q) { const f = field(); if (c.do === 'filter' && f && !foreign) return { go: () => fill(f, c.q) }; const chip = c.do === 'filter' && !foreign && pick(plain(c.q), (e) => e.tagName !== 'A'); if (chip && chip.s > .8 && !risk(chip.e)) return { go: () => press(chip.e, chip.n, true) }; const t = spot(c.q, true); return t && t.els.length ? { go: async () => ({ back: await light(t.els), text: secret() ? 'There.' : t.name }) } : notHere(c.q); }
      if (c && c.do === 'close' && opened && /\b(?:that|it|this)\b/.test(plain(s)) && seen(opened)) { const e = opened; opened = null; return { go: async () => { if (e.matches('[role=dialog],dialog')) { const x = [...e.querySelectorAll('button')].find((b) => /^(?:close|×|✕|x|done)$/i.test(cname(b))); if (x) x.click(); else if (e.close) e.close(); return { text: 'Closed.' }; } return press(e, cname(e), false); } }; }
      if (!w || c && !/^(?:tab|page|link)$/.test(c.do)) return null;
      if (k === 'room' && w.by) { const x = step(w.by); return x ? goTo(x, `${w.by > 0 ? vary('Next', 'After this', 'Next up') : 'Before this'}: ${x.t}.`) : null; }
      if (k === 'home') return goTo({ href: o.root + 'renaissance/home.html' }, 'Home.');
      if (k === 'front') { const r = room(), x = r.l[0]; return x && x.p !== P().id ? goTo(x, `${x.t}.`) : goTo({ href: o.root + 'renaissance/home.html' }, 'This is the first page of its room, so here is Home.'); }
      if (c) return null;
      if (k === 'again' && last && last.el.isConnected) return { go: async () => ({ back: await light(last.all || [last.x ? last.x.el : last.el]), text: last.x && !secret() ? `${say1(last.x)}: ${last.x.value}.` : 'There.' }) };
      if (k === 'shut') { const e = opened || [...D.querySelectorAll('.hub-more[aria-expanded=true],details[open]>summary')].find(seen); if (e && seen(e)) { opened = e; return this.plan('close it', { do: 'close' }); } return null; }
      if (k === 'fill') { const f = field(); return f && !foreign ? { go: () => fill(f, w.q) } : null; }
      if (k === 'press' || k === 'switch') {
        if (foreign) return null; const q = plain(w.q), b = (k === 'switch' && pick(q, onOff)) || pick(q), d = !b || b.s < .9 ? choose(q) : null;
        if (d) return { go: () => { const was = d.s.selectedIndex, set = (i) => { d.s.selectedIndex = i; d.s.dispatchEvent(new Event('input', { bubbles: true })); d.s.dispatchEvent(new Event('change', { bubbles: true })); }; set(d.i); glow([d.s], 1500); return { text: `${d.s.options[d.i].text}.`, back: () => set(was) }; } };
        if (b && (k !== 'switch' || onOff(b.e) || b.s > .95) && (w.sure || k === 'switch' || b.s > .8 && (b.e.tagName !== 'A' || b.s > .95))) {
          if (b.more.length && b.s < 1.9) { const l = [b.n, ...b.more]; return { tell: reply(`Which one: ${l.slice(0, -1).join(', ')} or ${l[l.length - 1]}?`, { chips: l.slice(0, 4).map((x) => `Press ${x}`), from: '' }) }; }
          if (b.e.tagName === 'A' && !own(b.e)) return { tell: reply(`“${b.n}” leads out of Olympus, so I leave that tap to you.`, { from: '' }) };
          if ((b.s < .86 || !b.lit) && !risk(b.e)) return { tell: reply(k === 'switch' ? `The nearest switch here is “${b.n}”. Is that the one?` : `Do you mean “${b.n}”?`, { chips: [k === 'switch' ? `Turn ${w.on ? 'on' : 'off'} ${b.n}` : `Press ${b.n}`], from: '' }) };
          const no = risk(b.e); if (no) return { tell: reply(no, { from: '' }) }; return { go: () => press(b.e, b.n, k === 'switch' ? w.on : w.shut ? false : w.open ? true : null) };
        }
        if (w.soft) return null;
        if (w.sure && DANGER.test(w.q) || LEAVE.test(w.q) && w.sure) return null;
        if (!w.sure && !w.shut) { if (/\b(?:filter|search)\b/.test(q)) { const f = field(), t = f ? { els: [f] } : spot(q); if (t && t.els.length) return { go: async () => ({ back: await light(t.els), text: f ? 'Here is the search. Say “search for” and a word, and I fill it in.' : 'There.' }) }; return { tell: reply('This page has no filter and no search.', { from: '' }) }; } if (w.open && !w.go) return null; const t = w.open && spot(w.q); return t && t.els.length && t.s > 1 ? { go: async () => ({ back: await light(t.els), text: secret() ? 'There.' : `${t.name}.` }) } : null; }
        const l = this.buttons().slice(0, 6); return { tell: reply(`${vary(`I see no “${w.q}” to press here.`, `Nothing on this page is called “${w.q}”.`)}${l.length ? ` There is ${l.slice(0, -1).join(', ')}${l.length > 1 ? ' and ' : ''}${l[l.length - 1]}.` : ''}`, { chips: l.slice(0, 3).map((x) => `Press ${x}`), from: '' }) };
      }
      if (k === 'show' && / (?:button|switch|toggle|tab|link|checkbox)$/.test(w.q)) { const b = pick(w.q.replace(/ \w+$/, '')); if (b) return { go: async () => ({ back: await light([b.e.labels && b.e.labels[0] && !b.e.matches('button') ? b.e.labels[0] : b.e]), text: onOff(b.e) ? `${b.n}: ${state(b.e) ? 'on' : 'off'}.` : `${b.n}.` }) }; }
      if (k === 'show') { const t = spot(w.q, w.sure); if (t && t.els.length && (w.sure || t.count || t.s > .74)) return { go: async () => { const b = await light(t.els); if (t.count) last.all = t.els; return { back: b, text: secret() ? 'There.' : /[.!?]$/.test(t.name) ? t.name : t.name + '.' }; } }; return w.sure || t && t.none ? (t && t.none ? { tell: reply(`${t.none}${(() => { const e = elsewhere(t.noun === 'day' ? 'calendar p&l' : w.q); return e.length ? ` ${e[0].label} has them: ${low1(e[0].d)}.` : ''; })()}`, { links: elsewhere(t.noun === 'day' ? 'calendar p&l' : w.q).map(({ href, label }) => ({ href, label })), from: '' }) } : notHere(w.q)) : null; }
      if (k === 'newest' && w.show) { const n = secret() ? null : newest(w); return n ? { go: async () => ({ back: await light([n.el]), text: one(n.text, 90) }) } : null; }
      if (k === 'no') { const b = pick(plain(`${w.verb} ${w.q}`)) || pick(w.verb); const no = b && risk(b.e); return no ? { tell: reply(no, { from: '' }) } : null; }
      if (k === 'top' && w.show) { const r = secret() ? null : top(w); return r ? { go: async () => ({ back: await light([r.el.closest('td,li') || r.el]), text: r.text }) } : w.here ? { tell: reply('I cannot rank that here: the page gives me no numbers for it.', { from: '' }) } : null; }
      return null;
    },
    buttons(sw) { const l = []; controls().filter((e) => !sw || onOff(e) || e.tagName === 'SELECT').forEach((e) => { const n = cname(e); if (e.tagName !== 'A' && n.length > 1 && n.length < 31 && !/[$−%]|\d, /.test(n) && !/^switch to (?:light|dark)/i.test(n) && !/…$/.test(n) && !l.includes(n) && !risk(e)) l.push(n); }); return l; },
    /** an answer about what stands on the page, or null: the mind has it */
    async answer(s) {
      const w = want(s), k = w && w.k; if (!k) return null; cache = null; const show = { chips: ['Show me where'] };
      if (k === 'where' || k === 'room' && !w.by) { const r = room(), p = P(), x = (i) => r.l[(r.i + i + r.l.length) % r.l.length].t; if (k === 'room') return r.l.length ? reply(`${r.name || 'Trading'} has ${r.l.length} pages. ${r.l.slice(0, 12).map((z) => z.t).join(', ')}${r.l.length > 12 ? ' and more' : ''}.`, { from: '', chips: ['Next dashboard'], private: false }) : null; const at = [...D.querySelectorAll('h2,h3')].filter((h) => seen(h) && box(h).top < W.innerHeight * .6 && box(h).bottom > 0 && !h.closest('#jarvis-any')).pop(); return reply(`${p.name}${p.room && p.room !== p.name ? `, in ${p.room}` : ''}${r.i >= 0 && r.l.length > 2 ? `, page ${r.i + 1} of ${r.l.length}. Before it ${x(-1)}, after it ${x(1)}` : ''}.${at && !secret() ? ` You are at “${text(at, 50)}”.` : ''}`, { from: '', chips: ['Next dashboard', 'Explain this page'], private: mine() }); }
      if (k === 'when') return age(w);
      if (k === 'controls') { const l = w.of === 'links' ? [...new Set(controls().filter((e) => e.tagName === 'A' && own(e) && !DANGER.test(cname(e)) && cname(e).length > 2).map(cname))] : w.of === 'switches' ? this.buttons(true) : this.buttons(); if (w.of === 'switches' && !l.length) l.push(...this.buttons()); if (!l.length) return reply(w.of === 'links' ? 'No doors on this page. Say a page by its name and I open it.' : 'Nothing to press here. You can scroll, or ask me about a number.', { from: '' }); return reply(`${w.of === 'links' ? 'From here you can open' : w.of === 'switches' ? 'You can change' : 'You can press'} ${l.slice(0, 9).join(', ')}${l.length > 9 ? `, and ${l.length - 9} more` : ''}.`, { from: '', chips: l.slice(0, 3).map((x) => `${w.of === 'links' ? 'Open' : 'Press'} ${x}`) }); }
      if (secret()) return null;
      if (k === 'says') { const g = gist(); if (!g || !g.lines.length && !g.big.length) return null; return reply([g.lines.join(' '), g.big.length ? g.big.join('\n') : ''].filter(Boolean).join('\n\n'), { chips: ['How old are these numbers?'] }); }
      if (k === 'top') { const r = top(w); return r ? reply(r.text, { chips: ['Show me where', 'Is that good or bad?'], x: r.x && r.x.node ? r.x : null }) : w.here ? reply('The page gives me no numbers I could rank that way.', { from: '' }) : null; }
      if (k === 'newest') { const n = newest(w); return n ? reply(n.text, show) : w.here ? reply('Nothing on this page runs by time, so I cannot say which is newest.', { from: '' }) : null; }
      if (k === 'count') { const t = count(w); return t ? reply(t, show) : null; }
      if (k === 'part') { const t = part(w.q); return t ? reply(t, show) : null; }
      if (k === 'mean') { const t = T.word(w.w), x = nums().filter((z) => !z.prose && fit(w.w, z.label) > .6).sort((a, b) => fit(w.w, b.label) - fit(w.w, a.label))[0], l = x ? null : lineOf(w.w); if (!t && !l) return null; if (x) hold(x); return reply(`${t ? `${t.name}: ${t.what}` : `The page puts it this way: “${l}”`}${x ? ` Here it stands at ${x.value}.` : ''}${t && t.moves ? ` What moves it: ${low1(t.moves)}` : ''}`, { from: t ? 'JARVIS word list' : 'this page', chips: x ? ['Show me where', 'Is that good or bad?'] : undefined, x }); }
      if (k === 'value') { const t = value(w); if (t) return reply(t, { chips: ['Show me where', 'What does it mean?'], x: last && last.x }); return null; }
      return null;
    },
    /** nobody had an answer: the line of this page that comes closest, quoted */
    weak(s) { const w = want(s); if (w && w.k === 'no') return reply(vary('That one stays with your finger: I do not send, pay, delete or reset anything on a page.', 'I leave that to you. Sending, paying and deleting are never done by me.'), { from: '' }); if (secret()) return null; const q = core(s), l = lineOf(q.replace(/^(?:what|whats|who|when|where|why|how|which|is|are|does|do|did|can|tell me|explain)\b/, ''), .6); if (l) return reply(`${vary('The closest thing on this page:', 'This page only says:')} “${l}”`, { chips: ['Show me where'] }); const m = w && (w.k === 'value' || w.k === 'count') && HERE.test(plain(s)) && /^(?:(?:what|whats)(?: is| are)?|how much(?: is| are)?|how many|how high is|how low is) (?:the |my )?(.{3,30}?)(?: are there| is there| are| do i have)?$/.exec(plain(s).replace(HERE, '')); return m ? notHere(m[1]).tell : w && w.k === 'show' ? notHere(w.q).tell : null; },
    changed, gist, chart,
  };
  /* the sentence of the page that carries these words */
  function lineOf(q, min) {
    const a = words(q); if (a.length < 1 || min && a.length < 2) return ''; let b = null; unfolded(() => { for (const e of main().querySelectorAll('p,li,td,dd,figcaption,h2,h3')) { if (e.closest(SKIPS + ',nav,button,form') || !seen(e)) continue; const t = text(e, 500); if (HID.test(t) || t.length < 12) continue; for (const z of SENT(t)) { const x = words(z), n = a.filter((w) => x.some((y) => same(w, y))).length / a.length; if (n >= (min || 1) && x.length > a.length && (!b || n > b.n || n === b.n && z.length < b.t.length)) b = { n, t: one(z, 260), e }; } } }); if (b) last = { el: b.e }; return b ? b.t : '';
  }
}
