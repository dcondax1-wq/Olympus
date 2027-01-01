// JARVIS on every page, what he can DO there by voice (loaded with anywhere-ask.js, on the first tap). docs/JARVIS_ANYWHERE.md
//   pure, tested in node (tests/test_commands_lines.mjs):
//     fix(text, learned) -> the sentence with the words phones mishear put right        noise(text) -> true: a cough or a filler, nobody asks it
//     correction(text) -> { right, wrong? } | null    "no, I said ATLAS", "not Larry, Zlarior"
//     parse(text, page) -> { do, ... } | null         page = { pages: [{ name, href }], tabs: [names], links: [names] }; null = a question, not a command
//     split(text, page) -> [text, ...]                two commands in one sentence; one that only looks like two stays whole
//     can(page, used) -> the ten best sentences for this page, the ones he uses first
//   in the page: look(doc) -> page + the elements,  run(cmd, doc, seen) -> { text, back? } | null (back() undoes it)
// SAFE ONLY: it scrolls, goes to pages of this site, chooses tabs, opens folded parts, filters, and changes size and light. A plain button is never pressed,
// and nothing whose words are about an order, a bot, money leaving or deleting. No network, no outside host.
const one = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 300);
export const bare = (t) => one(t).toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9$%. ]+/g, ' ').replace(/\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const POLITE = /^(?:(?:hey|hi|ok|okay|yo|please|jarvis|alright|so|um|uh|well|now|sir|just|can you|could you|would you|will you|i want you to|i want to|id like to|lets|let us)\b ?)+/;
const core = (t) => bare(t).replace(POLITE, '').replace(/ ?\b(?:please|jarvis|for me|thanks|thank you|will you|would you|right now)$/g, '').replace(/ ?\b(?:please|jarvis)$/, '').trim();
export const DANGER = /\b(?:arm(?:ed|ing)?|disarm|buy|sell|order|trade now|flatten|start|stop|restart|kill|pay|send|post|publish|delete|remove|erase|reset|clear|sign ?out|log ?out|unlock|withdraw|request payout|install|download)\b/i;

/* ---------------------------------------------------------------- hearing */
const ACC = '(?=$| (?:doing|account|balance|room|today|bot|trade|trades|trading|up|down|now|this|safe|ok|okay|and|or|payout|floor|funded|in a|make|made|have|has|need|lose|lost)\\b)';
const WORDS = [
  [/\b((?:how is|hows|how s|how are|how did|about|does|did|is|has|show me|open|for|on|of|and|explain|check) )(?:at last|that last|at least|at lass|at las|atlas s|the atlas)\b/gi, '$1ATLAS'], [new RegExp('\\b(?:at last|at lass)' + ACC, 'gi'), 'ATLAS'],
  [/\b(?:the larry or|the lariat|the larier|zee larry or|z larry or|zlario|zlarry or|larry or|clario?r|the lorry or|zolario|s larior|z larior|slarior|the la rior|xlarior)\b/gi, 'Zlarior'],
  [/\b(?:m n q|m and q|em en q|em and q|men q|mn q|m n queue|m and queue)\b/gi, 'MNQ'], [/\b(?:n q|end q|en q|an q|n queue|end queue|enqueue)\b/gi, 'NQ'],
  [/\b(?:cal ?she|call she|cow she|cal shee|kal she|kelshi|kalshee|calshi|culture bot)\b/gi, 'Kalshi'], [/\b(?:m f f u|mf fu|m double f u|em eff eff you|muffu)\b/gi, 'MFFU'],
  [/^((?:hey|hi|ok|okay)[ ,]+)(?:travis|jervis|charvis|jarvi|javis|service|jar vis|chavez|jarvus)\b/i, '$1JARVIS'], [/^(?:jervis|charvis|javis|jar vis|jarvus)\b/i, 'JARVIS'], [/\bpay outs?\b/gi, (m) => m.replace(' ', '')], [/\b(?:v i x|the vicks)\b/gi, 'VIX'],
];
export function fix(text, learned) {
  let t = one(text); for (const [r, to] of WORDS) t = t.replace(r, to);
  for (const [w, to] of Object.entries(learned || {})) t = t.replace(new RegExp('\\b' + w.replace(/[^a-z0-9 ]/gi, '') + '\\b', 'gi'), () => to);
  return t;
}
export function noise(text) { const t = bare(text); return !t || /^(?:u+h+|u+m+|h+m+|m+h*m*|ah+|oh|eh|er+m?|uh huh|mm hmm|the|a|and|but|so|like|music|laughter|applause|cough(?:ing|s)?|ha(?: ha)*|la(?: la)*|shh+|you know|i mean|hey|hello hello)$/.test(t.replace(/[[\]()]/g, '')) || /^(?:(?:um|uh|hmm|mm|ah|er) ?)+$/.test(t); }
const PLAIN = /^(?:the|a|an|it|is|are|was|and|or|not|no|yes|yeah|i|you|me|my|to|of|in|on|for|that|this|up|down|one|two|buy|sell|stop|start|open|close|go|account|trade|today|tomorrow)$/;
export function correction(text) {
  const t = one(text).replace(/[.!?]+$/, ''); let m;
  if ((m = /^(?:no[, ]+)?(?:i (?:said|meant)|it(?:'s| is)) (.{2,40}?),? not (.{2,40})$/i.exec(t))) return { right: m[1].trim(), wrong: m[2].trim() };
  if ((m = /^(?:no[, ]+)?not (.{2,40}?)(?:,| but) (?:i (?:said|meant) )?(.{2,40})$/i.exec(t))) return { right: m[2].trim(), wrong: m[1].trim() };
  if ((m = /^(?:no|nope|wrong)[, ]+(?:i (?:said|meant)) (.{2,120})$/i.exec(t)) || (m = /^i (?:said|meant) (.{2,120})$/i.exec(t))) return { right: m[1].trim() };
  return null;
}
/** may this pair be kept for next time? Never an everyday word, never more than three words */
export const learnable = (c) => !!c && !!c.wrong && [c.wrong, c.right].every((x) => { const w = bare(x).split(' '); return w.length <= 3 && bare(x).length >= 3 && !w.every((y) => PLAIN.test(y)); }) && !DANGER.test(c.right + ' ' + c.wrong) && bare(c.right) !== bare(c.wrong);
/** the corrected sentence: the wrong word swapped, or the one that sounds most like the right one; else what he says he said */
export function mend(last, c) {
  if (!last || !c) return ''; const words = one(last).split(' ');
  if (c.wrong) { const r = new RegExp('\\b' + c.wrong.replace(/[^a-z0-9 ]/gi, '.?') + '\\b', 'i'); return r.test(last) ? one(last).replace(r, () => c.right) : ''; }
  const n = c.right.split(' ').length; if (n > 3) return c.right; if (n >= words.length) return c.right;
  let best = null; for (let k = Math.max(1, n - 1); k <= n + 2; k++) for (let i = 0; i + k <= words.length; i++) { const s = like(sound(words.slice(i, i + k).join('')), sound(c.right)); if (!best || s > best.s) best = { s, i, k }; }
  return best && best.s >= .5 ? words.slice(0, best.i).concat(c.right, words.slice(best.i + best.k)).join(' ') : '';
}
const sound = (w) => w.toLowerCase().replace(/[^a-z]/g, '').replace(/[aeiouyh]+/g, '').replace(/z/g, 's').replace(/[ckq]/g, 'k').replace(/(.)\1+/g, '$1');
function like(a, b) { if (!a || !b) return 0; const L = [...Array(b.length + 1).keys()]; for (let i = 1; i <= a.length; i++) { let p = L[0]; L[0] = i; for (let j = 1; j <= b.length; j++) { const q = L[j]; L[j] = Math.min(L[j] + 1, L[j - 1] + 1, p + (a[i - 1] === b[j - 1] ? 0 : 1)); p = q; } } return 1 - L[b.length] / Math.max(a.length, b.length); }

/* ---------------------------------------------------------------- what he wants */
const NTH = { first: 1, '1st': 1, one: 1, top: 1, second: 2, '2nd': 2, two: 2, third: 3, '3rd': 3, three: 3, fourth: 4, '4th': 4, four: 4, fifth: 5, '5th': 5, five: 5, sixth: 6, '6th': 6, six: 6, seventh: 7, '7th': 7, seven: 7, eighth: 8, ninth: 9, tenth: 10, last: -1, bottom: -1 };
const NTHS = Object.keys(NTH).join('|'), THING = '(?:one|card|item|row|link|story|trade|result|page|picture|account|lead|note|entry)';
const nameIn = (list, want) => {
  const w = bare(want).replace(/^(?:the|my) /, '').replace(/ (?:page|room|tab|section|screen)$/, ''); if (w.length < 2) return -1;
  const L = list.map((x) => bare(x)); let i = L.indexOf(w); if (i < 0 && w.length > 3) { const hit = L.map((x, k) => (x && (x.startsWith(w + ' ') || x.endsWith(' ' + w) || x === w + 's' || x + 's' === w) ? k : -1)).filter((k) => k >= 0); if (hit.length === 1) i = hit[0]; } return i;
};
export function parse(text, page) {
  const t = core(text), P = Object.assign({ pages: [], tabs: [], links: [] }, page); let m; const is = (r) => (m = r.exec(t));
  if (!t || t.length > 90 || /^(?:dont|do not|never(?! mind)|no dont|not yet)\b/.test(t)) return null;
  if (is(/^(?:never ?mind|forget (?:it|that|about it)|cancel(?: that| it)?|nothing|no thats wrong|leave it|scratch that|never ?mind (?:that|it))$/)) return { do: 'never' };
  if (is(/^(?:undo(?: that| it| this)?|take (?:that|it) back|put it back|change it back)$/)) return { do: 'undo' };
  if (is(/^(?:what can (?:i|you) (?:say|do|ask)(?: (?:here|on this page|to you))?|(?:show|give|tell|read) me (?:the |your )?commands|(?:what are )?(?:the|your) commands|commands|help(?: me)?(?: here)?|what are my options(?: here)?)$/)) return { do: 'can' };
  if (is(/^(?:(?:im|i am) driving|driving mode(?: on)?|drive mode(?: on)?|start driving mode|car mode(?: on)?|hands free(?: mode)?(?: on)?)$/)) return { do: 'drive', on: true };
  if (is(/^(?:(?:im|i am) (?:done|not) driving(?: anymore)?|(?:stop|end|leave) (?:driving|drive|car) mode|(?:driving|drive|car|hands free) mode off|(?:im|i am) (?:parked|there|here now))$/)) return { do: 'drive', on: false };
  if (is(/^(?:(?:start |keep )?(?:listen(?:ing)?|wait(?:ing)?) for (?:hey |your name|the wake word)(?:jarvis)?|(?:turn on|switch on|enable) (?:hey jarvis|hey|the wake word|wake word)|(?:hey jarvis|hey|wake word) on)$/) || /^(?:start |keep )?listen(?:ing)? for (?:hey jarvis|your name)$/.test(bare(text))) return { do: 'wake', how: 'word', on: true };
  if (/^(?:turn on |switch on |enable )hey jarvis$|^hey jarvis on$/.test(bare(text))) return { do: 'wake', how: 'word', on: true };
  if (/^(?:stop listening for (?:hey jarvis|your name|me|claps)|(?:turn off|switch off|disable) (?:hey jarvis|the wake word|wake word|claps|two claps)|hey jarvis off|claps off|stop listening)$/.test(bare(text))) return { do: 'wake', on: false };
  if (is(/^(?:listen for (?:two )?claps?|(?:turn|switch) on (?:two )?claps|(?:two )?claps on|wake (?:up )?(?:when|if) i clap)$/)) return { do: 'wake', how: 'claps', on: true };
  if (is(/^(?:go |take me |move )?back(?: (?:a|one) page| to the (?:last|previous) page)?$|^(?:the )?(?:previous|last) page$/)) return { do: 'back' };
  if (is(/^(?:go )?forward(?: a page)?$/)) return { do: 'forward' };
  if (is(/^(?:(?:go to |show me |open )?(?:the )?next(?: (?:one|card|item|section|part|story|trade|account|lead))?|keep going down)$/)) return { do: 'step', by: 1 };
  if (is(/^(?:(?:go to |show me |open )?(?:the )?(?:previous|one before)(?: (?:one|card|item|section|part|story|trade|account|lead))?|(?:the )?last one again)$/)) return { do: 'step', by: -1 };
  if (is(/^(?:scroll |go |jump |back |take me |bring me )?(?:back )?(?:all the way )?(?:to the )?(?:very )?(top|bottom|end|start)(?: of (?:the|this) page)?$/) && t !== 'end' && t !== 'start' && t !== 'go start' && t !== 'go end') return { do: 'scroll', to: /top|start/.test(m[1]) ? 'top' : 'bottom' };
  if (is(/^(?:scroll|move|page|go|a (?:bit|little)) (?:a (?:bit|little) )?(up|down)(?: (?:a (?:bit|little)|more|some|further|again|a page))*$|^(?:scroll|keep scrolling|more scrolling)$|^(?:(?:a (?:bit|little) )?(?:further(?: down)?|lower|higher))$/)) return { do: 'scroll', by: m[1] === 'up' || t.endsWith('higher') ? -1 : 1, bit: /\b(?:bit|little)\b/.test(t) };
  if (is(/^(?:(?:make|show) (?:it|this|the (?:text|words|page|numbers|letters)|everything) )?(?:a (?:bit|little|lot) |much )?(bigger|larger|smaller)(?: (?:text|words|letters|print|please))?$|^zoom (in|out)(?: a (?:bit|little))?$|^(?:i cant (?:read|see) (?:this|it|that)|(?:its? |thats? )?(?:way )?too (small|big))$/)) return { do: 'size', by: /smaller|out|too big/.test(t) ? -1 : 1 };
  if (is(/^(?:(?:normal|regular|original|default) size|reset (?:the )?(?:size|zoom))$/)) return { do: 'size', by: 0 };
  if (is(/^(?:(?:turn on|switch to|use|go to|go|make it|set it to|change to|put it in|turn it) )?(?:the )?(light|dark|bright|night)(?: (?:mode|theme|colou?rs|look|screen|page))?$/) && (t.includes(' ') || t === 'dark') && !/^(?:the )?(?:light|night)$/.test(t)) return { do: 'look', to: /dark|night/.test(m[1]) ? 'dark' : 'light' };
  if (is(/^(?:read|say)(?: me)? (?:this|the|that)(?: whole| entire)? ?(?:page|screen|article|all)?(?: (?:to me|out loud|aloud|out))*$|^read (?:it )?(?:to me|out loud|aloud)$|^read (?:me )?everything(?: here)?$/)) return { do: 'read' };
  if (is(/^(?:(?:reload|refresh)(?: (?:this|the|it))?(?: page)?|update (?:this|the) page)$/)) return { do: 'reload' };
  if (is(/^(?:close (?:this|that|it|yourself|the window)|close|go away|dismiss(?: (?:this|that|it))?|hide|thats all|thank you thats all)$/)) return { do: 'close' };
  if (is(/^(?:explain|what (?:does|do|is)|whats|tell me about|describe|help me read|read) (?:this|that|the|these) (?:chart|graph|picture|line|curve|diagram|candles)(?: (?:mean|say|show|tell me|saying|showing|here))*$|^what am i (?:seeing|looking at) (?:on|in) (?:this|the) (?:chart|graph)$/)) return { do: 'chart' };
  if (is(/^(?:compare|and compare) (?:it|this|that|these)(?: page| number| one)? (?:with|to|against|and) (.{3,40})$|^how does (?:it|this|that) compare (?:with|to) (.{3,40})$/)) return { do: 'compare', to: m[1] || m[2] };
  if (is(new RegExp(`^(?:open|show|show me|tap|pick|choose|select|go to|click|click on|take|press)(?: up)? (?:the |number )?(?:(${NTHS})(?: ${THING})?|(\\d{1,2})(?:st|nd|rd|th)?(?: ${THING})?)$`)) && !/^(?:show|show me|take|press|go to) (?:one|two|three|four|five|six|seven)$/.test(t)) return { do: 'nth', n: m[1] ? NTH[m[1]] : +m[2] };
  if (is(new RegExp(`^(?:the |that )?(${NTHS.split('|').filter((x) => /[a-z]{2}(?:st|nd|rd|th)$|first|second|third/.test(x) && x !== 'bottom').join('|')}) (?:one|card|item)$`))) return { do: 'nth', n: NTH[m[1]] };
  if (is(/^(?:(?:only |just )(?:show(?: me)?|the)|show(?: me)? only|show(?: me)? just|filter(?: (?:by|for|to|it by|it to|this by))?|search (?:this page|here) for|narrow (?:it )?(?:down )?to) (?:the )?(.{2,40})$/)) return { do: 'filter', q: m[1] };
  if (is(/^(?:show (?:me )?(?:all|everything)(?: again)?|(?:clear|remove|drop) (?:the |that )?(?:filter|search)|no filter|everything again)$/)) return { do: 'filter', q: '' };
  if (is(/^(?:find|look for|where is|wheres|where does it say|scroll to|go down to|jump to|take me to) (?:the |my )?(.{2,40}?) (?:on (?:this|the) (?:page|screen)|here)$|^(?:scroll|jump) (?:down |up )?to (?:the |my )?(.{2,40}?)(?: (?:part|section))?$/)) return { do: 'find', q: m[1] || m[2] };
  if (is(/^(?:open|expand|unfold|show me|show) (?:all )?(?:the )?(?:details|more|rest|folded parts?)$|^(?:show more|more details|tell me more here)$/)) return { do: 'unfold' };
  if (is(/^(?:open|go to|show me|show|take me to|switch to|bring up|pull up|get me to|go back to|jump to|choose|pick|select|tap|click|click on|open up|view|see)(?: me)? (?:the |my )?(.{2,40})$|^(.{3,30}?) (?:page|room|tab)$/)) {
    const w = m[1] || m[2]; if (DANGER.test(w)) return null; let i = nameIn(P.tabs, w);
    if (i >= 0) return { do: 'tab', i, name: P.tabs[i] }; i = nameIn(P.pages.map((x) => x.name), w); if (i >= 0) return { do: 'page', href: P.pages[i].href, name: P.pages[i].name };
    i = nameIn(P.links, w); if (i >= 0) return { do: 'link', i, name: P.links[i] };
  }
  return null;
}
const ASKS = /^(?:tell|what|whats|how|hows|is|are|show|read|when|why|who|where|which|remind|add|did|do|does|explain|say|give|compare|put|make a|note|play|turn|set)\b/i, GOES = new Set(['page', 'link', 'tab', 'nth', 'back', 'forward', 'scroll', 'step', 'size', 'look', 'filter', 'find', 'read', 'unfold']);
/** `also` = f(text) -> true when it is a command of another list (the house) */
export function split(text, page, also) {
  const t = one(text), known = (s) => { const c = parse(s, page); return c ? GOES.has(c.do) : !!(also && also(s)); }, whole = parse(t, page); if (whole || (also && also(t))) return [t];
  for (const m of t.matchAll(/(?:,? and then |,? then |,? and also |,? and |, )/gi)) {
    const a = t.slice(0, m.index).trim(), b = t.slice(m.index + m[0].length).trim(); if (!a || !b || !known(a)) continue;
    if (known(b)) return [a, b]; const rest = split(b, page, also); if (rest.length > 1) return [a, ...rest].slice(0, 4); if (ASKS.test(b)) return [a, b];
  }
  return [t];
}

/* ---------------------------------------------------------------- the ten best here */
export function can(page, used) {
  const P = Object.assign({ pages: [], tabs: [], links: [], charts: 0, nums: 0, items: 0, search: false, long: false, p: 0 }, page), U = used || {}, L = [], add = (k, s, w) => { if (s) L.push({ k, s, w: w + Math.min(6, U[k] || 0) * 2 }); };
  add('explain', P.p === 2 ? '' : 'What am I looking at?', 10); add('chart', P.charts ? 'Explain this chart' : '', 9.5); add('good', P.good ? 'Is that good?' : '', 9); add('read', P.p === 2 ? '' : 'Read this page to me', 8);
  add('tab', P.tabs[1] ? `Open ${P.tabs[1]}` : '', 8.5); add('nth', P.items > 2 ? 'Open the third one' : '', 7.5); add('step', P.items > 1 ? 'Next one' : '', 7); add('filter', P.search ? 'Only show me ATLAS' : '', 7.2);
  add('scroll', P.long ? 'Scroll down' : '', 6.5); add('compare', P.nums && P.p !== 2 ? 'Compare it with last week' : '', 6.8); add('back', 'Go back', 6); add('size', 'Bigger', 5.5); add('look', 'Light mode', 4.6);
  add('ask', P.q || '', 8.8); add('page', 'Open Money and tell me what came in', 5); add('house', 'Lights off', 5.2); add('drive', 'I am driving', 4.4); add('wake', 'Listen for hey JARVIS', 4.2); add('undo', 'Undo that', 4);
  return L.sort((a, b) => b.w - a.w).slice(0, 10).map((x) => x.s);
}

/* ---------------------------------------------------------------- the page itself */
const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 8 && r.height > 8 && getComputedStyle(e).visibility !== 'hidden'; }, name = (e) => one(e.getAttribute('aria-label') || e.innerText || e.textContent, 60).split(/ {2,}|\n/)[0];
const own = (a) => { try { const u = new URL(a.href, location.href); return u.origin === location.origin && !a.hasAttribute('download') && /^https?:$/.test(u.protocol); } catch (_) { return false; } };
/** never private marks: only names of tabs, links and headings leave this function, and they stay in the page */
export function look(doc, map) {
  const main = doc.querySelector('main') || doc.body, not = (e) => !e.closest('#jarvis-any,[hidden],[aria-hidden=true]') && vis(e) && !DANGER.test(name(e));
  const tabs = [...doc.querySelectorAll('[role=tab],.tabbar a[href]')].filter((e) => not(e) && (e.tagName !== 'A' || own(e)) && name(e)), links = [...main.querySelectorAll('a[href]')].filter((e) => not(e) && own(e) && name(e) && !tabs.includes(e));
  const seen = new Set(), heads = [...main.querySelectorAll('h2,h3')].filter((e) => not(e)), box = (e) => e.closest('article,li,[class*=card],section') || e;
  let items = [...main.querySelectorAll('article,li,[class*=card]')].filter((e) => { if (!not(e) || e.offsetHeight < 44 || e.parentElement.closest('article,li,[class*=card]')) return false; return !seen.has(e) && seen.add(e); }); if (items.length < 2) items = heads.map(box).filter((e, i, L) => L.indexOf(e) === i);
  const charts = [...main.querySelectorAll('canvas,svg,img')].filter((e) => { const r = e.getBoundingClientRect(); return r.width >= 160 && r.height >= 80 && vis(e); }), search = [...doc.querySelectorAll('input[type=search],input[role=searchbox],input[placeholder*="earch" i],input[placeholder*="ilter" i]')].filter((e) => vis(e) && !e.closest('form[action]') && !e.closest('#jarvis-any'))[0] || null;
  return { pages: map || [], tabs: tabs.map(name), links: links.map(name), $: { tabs, links, items, charts, search, heads }, charts: charts.length, items: items.length, search: !!search, long: doc.documentElement.scrollHeight > innerHeight * 1.4 };
}
const nearest = (L) => { const y = innerHeight / 2; return L.map((e, i) => { const r = e.getBoundingClientRect(); return { i, d: Math.abs(r.top + Math.min(r.height, innerHeight) / 2 - y) }; }).sort((a, b) => a.d - b.d)[0]; };
let at = null, size = 1;                                                 // the card he is on, the size of the words
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches, glide = () => (calm() ? 'instant' : 'smooth');
export const here = () => at;
const mark = (e) => { const was = e.style.outline, off = e.style.outlineOffset; e.style.outline = '2px solid #a95cff'; e.style.outlineOffset = '4px'; setTimeout(() => { e.style.outline = was; e.style.outlineOffset = off; }, 1800); };
/** the chart in the middle of the screen: { title, words } from what is written on and round it */
export function chart(S) {
  const n = nearest(S.$.charts); if (!n) return null; const e = S.$.charts[n.i], c = e.closest('figure,article,section,[class*=card]'), h = c && c.querySelector('h1,h2,h3,h4,figcaption'), sum = c && c.querySelector('figcaption,p,[class*=sub],[class*=note]');
  const said = [e.getAttribute('aria-label'), e.getAttribute('alt'), e.querySelector && e.querySelector('title') && e.querySelector('title').textContent].map((x) => one(x, 300)).filter(Boolean)[0] || '';
  return { title: one(h && h.innerText, 80), words: [said, one(sum && sum.innerText, 300)].filter((x, i, L) => x && L.indexOf(x) === i).join(' '), box: c };
}
/** the page's own words, top to bottom, as he would read them aloud: headings and sentences, no menus, no buttons */
export function aloud(doc, max) {
  const main = doc.querySelector('main') || doc.body, out = []; let n = 0, last = '';
  for (const e of main.querySelectorAll('h1,h2,h3,p,li,dt,dd,td,figcaption')) {
    if (n > (max || 1400)) break; if (!vis(e) || e.closest('nav,button,form,[hidden],[aria-hidden=true],[data-private],.hub-fallback,.hub-hint,#jarvis-any') || e.querySelector('p,li,h2,h3')) continue;
    const t = one(e.innerText, 400); if (t.length < 3 || t === last || !/[a-z0-9]/i.test(t)) continue; last = t; out.push(/[.!?:]$/.test(t) ? t : t + '.'); n += t.length;
  }
  return out.join(' ');
}
export function run(c, doc, S) {
  const W = doc.defaultView, y = W.scrollY, up = () => W.scrollTo({ top: y, behavior: 'instant' }), go = (e) => { e.scrollIntoView({ block: 'center', behavior: glide() }); mark(e); };
  const leave = (href, text) => ({ text, leave: () => W.location.assign(href), back: () => W.history.back() });
  if (c.do === 'back') return W.history.length > 1 ? { text: 'Going back.', leave: () => W.history.back() } : { text: 'There is no page before this one.', keep: true };
  if (c.do === 'forward') return { text: 'Forward.', leave: () => W.history.forward() };
  if (c.do === 'reload') return { text: 'Loading it fresh.', leave: () => W.location.reload() };
  if (c.do === 'scroll') { const max = doc.documentElement.scrollHeight - W.innerHeight, to = c.to === 'top' ? 0 : c.to === 'bottom' ? max : y + c.by * W.innerHeight * (c.bit ? .35 : .8); if (max < 8 || (to <= 0 && y < 4) || (to >= max && y > max - 4)) return { text: max < 8 ? 'All of it is on the screen.' : to <= 0 ? 'This is the top.' : 'This is the end of the page.' }; W.scrollTo({ top: to, behavior: glide() }); return { text: '', back: up }; }
  if (c.do === 'size') { const was = size; size = c.by ? Math.max(.9, Math.min(1.6, +(size + c.by * .15).toFixed(2))) : 1; if (was === size) return { text: c.by > 0 ? 'That is as big as this page goes.' : 'That is the size it has.' }; const box = [...(doc.querySelector('main') || doc.body).children].filter((e) => !/^(?:HEADER|NAV|SCRIPT|STYLE)$/.test(e.tagName) && !/^(?:fixed|absolute)$/.test(getComputedStyle(e).position)), set = (v) => { size = v; for (const e of box) e.style.zoom = v === 1 ? '' : v; }; set(size); return { text: c.by > 0 ? 'Bigger.' : c.by < 0 ? 'Smaller.' : 'Normal size.', back: () => set(was) }; }
  if (c.do === 'look') { const T = W.OlyTheme; if (!T) return { text: 'This page has one look only.' }; const was = T.get(); if (was === c.to) return { text: `It is ${c.to} already.` }; T.set(c.to); return { text: c.to === 'dark' ? 'Dark.' : 'Light.', back: () => T.set(was) }; }
  if (c.do === 'page') return leave(c.href, `Opening ${c.name}.`);
  if (c.do === 'tab') { const e = S.$.tabs[c.i]; if (!e) return null; if (e.tagName === 'A') return leave(e.href, `Opening ${c.name}.`); const was = S.$.tabs.find((x) => x.getAttribute('aria-selected') === 'true'); e.click(); return { text: `${c.name}.`, back: was && was !== e ? () => was.click() : null }; }
  if (c.do === 'link') { const e = S.$.links[c.i]; return e ? leave(e.href, `Opening ${c.name}.`) : null; }
  if (c.do === 'nth' || c.do === 'step') {
    const L = S.$.items; if (!L.length) return { text: 'I see no list on this page to count.', keep: true };
    const from = at && L.includes(at) ? L.indexOf(at) : null, i = c.do === 'nth' ? (c.n < 0 ? L.length - 1 : c.n - 1) : from == null ? (y < 40 && c.by > 0 ? 0 : (nearest(L).i + c.by)) : from + c.by;
    if (i < 0 || i >= L.length) return { text: c.do === 'nth' ? `There are only ${L.length} here.` : i < 0 ? 'That is the first one.' : 'That was the last one.', keep: true };
    const e = L[i], was = at; at = e; const a = c.do === 'nth' ? (e.matches('a[href]') ? e : e.querySelector('a[href]')) : null, d = e.matches('details') ? e : e.querySelector('details');
    if (a && own(a) && !DANGER.test(name(a))) return leave(a.href, `Opening number ${i + 1}: ${name(e).slice(0, 40)}.`);
    if (d && c.do === 'nth') d.open = true; go(e); const h = e.querySelector('h2,h3,h4,b,strong'); return { text: `Number ${i + 1} of ${L.length}${h ? ': ' + name(h) : ''}.`, back: () => { at = was; if (d && c.do === 'nth') d.open = false; up(); } };
  }
  if (c.do === 'filter') {
    const f = S.$.search, set = (v) => { f.value = v; f.dispatchEvent(new Event('input', { bubbles: true })); f.dispatchEvent(new Event('change', { bubbles: true })); };
    if (f) { const was = f.value; set(c.q); return { text: c.q ? `Only ${c.q}.` : 'Everything again.', back: () => set(was) }; } if (!c.q) return { text: 'There is no filter on.' };
    return run({ do: 'find', q: c.q }, doc, S);
  }
  if (c.do === 'find') { const q = bare(c.q), main = doc.querySelector('main') || doc.body, hit = [...S.$.heads, ...main.querySelectorAll('p,li,td,dt,dd,b,span')].find((e) => vis(e) && !e.closest('[data-private],#jarvis-any') && e.innerText.length < 400 && bare(e.innerText).includes(q)); if (!hit) return { text: `I do not see "${c.q}" on this page.`, keep: true }; go(hit); return { text: '', back: up }; }
  if (c.do === 'unfold') { const L = [...doc.querySelectorAll('details:not([open])')].filter(vis); if (!L.length) return { text: 'Nothing is folded on this page.' }; L.forEach((d) => { d.open = true; }); return { text: `${L.length} opened.`, back: () => L.forEach((d) => { d.open = false; }) }; }
  return null;
}
