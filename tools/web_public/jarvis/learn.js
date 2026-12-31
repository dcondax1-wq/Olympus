// WHAT HE SAYS IN PASSING (12-30): people, dates, his work, his payday, how he likes answers, goals. Heard in an ordinary sentence, kept on this phone, never asked for twice.
//   import { learn, keyOf, workOf, goalsOf, homeOf } from './learn.js?v=1';
//   learn(text, now) -> [{ text, kind, key, who?, due?, ask?: 'health' | 'money' | 'private' | 'address' | 'legal' }]      [] = nothing worth keeping. Pure, his words only
//        key = the thing it is about ('payday', 'home', 'rel:sister', 'pref:sushi'): a second sentence with the same key is news about the same thing, not a second thing
//        ask = too private to keep without his yes
//   isTell(text) -> the whole message only tells something (no question, no order): then JARVIS may answer it himself
//   workOf(items) -> { days: [0-6], a, b } | null     goalsOf(items, today) -> [{ id, title, deadline }]     homeOf(items) -> 'Town' | ''
// Never kept: questions, orders, moods, guesses ("I think", "maybe"), "if" and "wish", what others said, what was ("used to"), passwords and numbers of cards, and
// numbers of his accounts (those have their own files and change by the hour). Nothing here goes to a provider or a log. Test: tests/test_n1230_learn.mjs.
import { hasSecret, dueIn, isName } from './memstore.js';

const clean = (s) => String(s || '').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').trim(), cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), low = (s) => String(s).toLowerCase().replace(/[^a-z0-9 ]+/g, '').trim();
const REL = 'mom|mother|dad|father|sister|brother|wife|husband|girlfriend|boyfriend|partner|son|daughter|boss|manager|friend|best friend|roommate|landlord|lawyer|accountant|dentist|doctor|barber|coach|neighbor|cousin|uncle|aunt|grandma|grandpa|teacher|dog|cat|business partner|coworker';
const NAME = "[A-Z][A-Za-z\\u00c0-\\u024f'-]{1,20}(?: [A-Z][A-Za-z\\u00c0-\\u024f'-]{1,20})?", DAYS = '(?:sun|mon|tues|wednes|thurs|fri|satur)days?', TIME = '\\d{1,2}(?::\\d\\d)?(?: ?[ap]\\.?m\\.?)?';
const LEAD = /^(?:(?:so|and|but|well|ok|okay|hey|jarvis|oh|yeah|yes|no|btw|by the way|also|look|listen|fyi|just so you know|for the record)[, ]+(?:that )?)+/i;
// a sentence that is not his own plain present fact
const NOT = /\?|\b(?:if|wish|imagine|suppose|pretend|maybe|perhaps|probably|might|could be|i think|i guess|not sure|i don'?t know|dunno|used to|no longer live|joking|kidding|lol|as if|would have|almost|what if)\b|\b(?:he|she|they|someone|everybody|people|the video|the article) (?:said|says|told|claims?|thinks?)\b|^(?:is|are|was|were|do|does|did|can|could|should|would|will|what|when|where|who|why|how|which)\b/i;
const ORDER = /^(?:please |can you |could you )?(?:add|remind|set|open|show|tell|give|find|search|play|call|text|send|write|draft|plan|move|delete|forget|stop|make|create|put|start|turn|run|check|look|read|help|explain|calculate|convert|translate|buy|order|book|cancel)\b/i;
// "remember that ..." is an order: act.js keeps it, with its own yes
const KEEPS = /^(?:(?:hey|ok|okay|so|and|please|jarvis|can you|could you|will you)[, ]+)*(?:remember|don'?t forget|keep in mind|memorize|note|save|write down|jot)\b/i;
const VAGUE = /^(?:it|this|that|these|those|them|him|her|you|one|some|more|everything|nothing|anything|something|the idea|the way|what|how|when|where|to (?:know|see|hear|go|sleep|eat|leave|stop|start|talk|ask|say|be honest)|a (?:coffee|break|drink|nap)|coffee|sleep|food|help)\b/i;
const OWN = /\b(?:atlas|zlarior|rapid|scalpers?|lit|evals?|payouts?|drawdown|nq|mnq|es|accounts?|balance|bots?|pc|computer|ninjatrader|olympus|jarvis|contracts?|trades?|trading)\b/i;
const HEALTH = /\b(?:diagnos\w*|medication|meds|pills?|depress\w*|anxiety|panic attacks?|therap(?:y|ist)|pregnan\w*|allerg\w*|disease|cancer|diabet\w*|surgery|adhd|autis\w*|hiv|epilep\w*|asthma|insomnia|blood pressure|addict\w*|alcoholi\w*|sober|rehab|suicid\w*)\b/i, MONEY = /\b(?:in debt|debts?|bankrupt\w*|credit score|salary|i (?:make|earn) (?:about |around )?\$?\d[\d,.]*k?|behind on (?:my )?(?:rent|bills|payments)|loans?|owe (?:the bank|the irs)|savings? (?:is|are|of)|net worth)\b/i, PRIV = /\b(?:broke up|breaking up|divorc\w*|cheat\w*|my ex\b|gay|bisexual|religio\w*|muslim|christian|jewish|catholic|atheist|hindu|buddhist|i voted?|republican|democrat|affair)\b/i, ADDR = /\b\d{1,5} (?:[A-Z][\w.]* ){1,3}(?:street|st|avenue|ave|road|rd|lane|ln|drive|dr|boulevard|blvd|court|ct|way|place|pl)\b/i, LEGAL = /\b(?:arrest\w*|lawsuit|sued|court date|probation|felony|immigration|visa status|green card|undocumented|warrant)\b/i;
export const secretKind = (t) => (HEALTH.test(t) ? 'health' : MONEY.test(t) ? 'money' : LEGAL.test(t) ? 'legal' : ADDR.test(t) ? 'address' : PRIV.test(t) ? 'private' : '');

/* ------------------------------------------------------------------------------------------------ the kinds of thing: [key, pattern, make] */
const val = (s, n) => clean(s).replace(/[.!,;]+$/, '').slice(0, n || 120);
const P = [
  // answers: how he likes them
  (s) => (/^(?:please )?(?:(?:keep|make) (?:it|your answers|answers|this) (?:short|shorter|brief)|(?:shorter|short|brief) answers?(?: please| from now on)?|(?:that|this) (?:was|is) too long|you talk too much|i (?:like|prefer|want) (?:short|shorter|brief|quick) answers?)(?: please| from now on)?$/i.test(s) ? { key: 'style', kind: 'pref', text: 'I prefer short answers' } : /^(?:please )?(?:(?:give me|i (?:like|prefer|want)) (?:more detail|details|long(?:er)? answers?|detailed answers?)|(?:longer|more detailed) answers?)(?: please| from now on)?$/i.test(s) ? { key: 'style', kind: 'pref', text: 'I prefer detailed answers' } : null),
  (s) => { const m = /^(?:(?:you can )?(?:please )?call me|my name is|everyone calls me|people call me) ([A-Za-z\u00c0-\u024f'-]{2,20})$/i.exec(s); return m && !/^(?:back|later|when|tomorrow|crazy|a|the|an|at|on|if|tonight|now|today|maybe)$/i.test(m[1]) ? { key: 'name', kind: 'pref', text: `Call me ${cap(m[1])}` } : null; },
  // his payday, his work
  (s) => { const m = new RegExp(`^(?:i(?:'m| am)? (?:get|getting) paid|(?:my )?pay ?day(?: is|'s)?|(?:my )?(?:next )?pay ?(?:check|day) (?:comes|is|lands|falls)|my next pay ?(?:day|check) (?:is|comes))\\b(.{3,60})$`, 'i').exec(s); if (!m || !new RegExp(`\\b(?:${DAYS}|\\d{1,2}(?:st|nd|rd|th)|month|week|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \\d)`, 'i').test(m[1])) return null; return { key: 'payday', kind: 'fact', text: s, date: true }; },
  (s) => { const m = /^i(?:'m| am)? (?:work|working) (?:at|for|in) (?:the |a |an )?(.{2,50})$/i.exec(s); return m && !/^(?:it|this|that|free|now|home today|myself today|fun|a living)\b|\b(?:today|tonight|right now|this week|tomorrow|at the moment)\b/i.test(m[1]) ? { key: 'work.place', kind: 'fact', text: s } : null; },
  (s) => (new RegExp(`^(?:i work|my shifts? (?:is|are|starts?|runs?)|my (?:work|usual) (?:hours|days|schedule) (?:are|is)|i(?:'m| am) (?:at work|on shift)) .*(?:${DAYS}|weekdays|weekends|weeknights|${TIME} (?:to|until|till|-) ${TIME}|nights)`, 'i').test(s) && !/\b(?:today|tonight|tomorrow|this (?:week|mon|tue|wed|thu|fri|sat|sun))/i.test(s) ? { key: 'work.hours', kind: 'fact', text: s } : null),
  (s) => (new RegExp(`^(?:my days? off (?:is|are)|i(?:'m| am)? (?:always )?off (?:on|every)|i have) (?:.*)(?:${DAYS}|weekends)(?: off)?$`, 'i').test(s) && /\boff\b/i.test(s) && !/\b(?:this|next|today|tomorrow)\b/i.test(s) ? { key: 'work.off', kind: 'fact', text: s } : null),
  // people: "my sister is called Lena", "Lena is my sister", "my sister Lena moved to ..."
  (s) => { const m = new RegExp(`^[Mm]y (${REL})(?:'s name)? (?:is |is called |is named |goes by |'s )(${NAME})$`).exec(s) || new RegExp(`^[Mm]y (${REL})'s name is (${NAME})$`).exec(s); return m && isName(m[2]) ? { key: `rel:${m[1].toLowerCase()}`, kind: 'person', who: m[2], text: `${m[2]} is my ${m[1].toLowerCase()}` } : null; },
  (s) => { const m = new RegExp(`^(${NAME}) is my (${REL})$`).exec(s); return m && isName(m[1]) ? { key: `rel:${m[2].toLowerCase()}`, kind: 'person', who: m[1], text: s } : null; },
  (s) => { const m = new RegExp(`\\b[Mm]y (${REL}),? (${NAME})\\b`).exec(s); return m && isName(m[2]) && !/^(?:is|and|was)$/i.test(m[2]) ? { key: `rel:${m[1].toLowerCase()}`, kind: 'person', who: m[2], text: `${m[2]} is my ${m[1].toLowerCase()}`, soft: true } : null; },
  (s) => { const m = new RegExp(`^(${NAME}|[Mm]y (?:${REL}))'s? (birthday|wedding|anniversary|graduation) (?:is|falls) (?:on )?(?:the )?(.{3,30})$`).exec(s) || new RegExp(`^([Mm]y) (birthday|anniversary|wedding) (?:is|falls) (?:on )?(?:the )?(.{3,30})$`).exec(s); return m && /\d|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b/i.test(m[3]) ? { key: `date:${low(m[1])}:${m[2].toLowerCase()}`, kind: /^my$/i.test(m[1]) ? 'fact' : 'person', ...(/^my$/i.test(m[1]) ? {} : { who: m[1].replace(/^my /i, '') }), text: s } : null; },
  (s) => { const m = new RegExp(`^(${NAME}) (?:owns|runs|manages|works (?:at|for|as)|lives in|teaches|drives|speaks|prefers|likes|loves|hates) (.{2,80})$`).exec(s); return m && isName(m[1]) && !VAGUE.test(m[2]) && !OWN.test(m[1]) ? { key: `who:${low(m[1])}:${/^\S+ (\w+)/.exec(s.slice(m[1].length - m[1].split(' ').pop().length))[1]}`, kind: 'person', who: m[1], text: s } : null; },
  // home, days, habits
  (s) => { const m = new RegExp(`^i (?:live|just moved|moved|'m based|am based) (?:in|to|near|at) (.{2,60})$`, 'i').exec(s); return m && (/^[A-Z]/.test(m[1]) || /\d/.test(m[1])) ? { key: 'home', kind: 'fact', text: s.replace(/^i (?:just )?moved to /i, 'I live in ') } : null; },
  (s) => { const m = new RegExp(`^i (?:usually |always |normally )?(wake up|get up|go to (?:bed|sleep)|train|work out|go to the gym|run|swim|study|eat (?:lunch|dinner)|have (?:lunch|dinner)) (?:.*?)(?:at|around|on|every|before|after) (?:.{1,40})$`, 'i').exec(s); return m && !/\b(?:today|tonight|tomorrow|yesterday|this (?:morning|evening|week))\b/i.test(s) ? { key: `habit:${low(m[1]).replace(/^(?:get|wake) up$/, 'wake')}`, kind: 'fact', text: s } : null; },
  (s) => { const m = /^i (?:drive|own|have) (an? (?:.{2,30} )?(?:car|truck|van|bike|motorcycle|dog|cat|boat|honda|toyota|ford|bmw|tesla|jeep|audi))$/i.exec(s); return m ? { key: `own:${low(m[1]).split(' ').pop()}`, kind: 'fact', text: s } : null; },
  // goals with a day on them, or named as one
  (s) => { const m = /^(?:my (?:big |main |next )?goal (?:is|for (?:this|the|next) (?:year|month|quarter|week) is)|the goal is) (?:to )?(.{4,120})$/i.exec(s) || /^i(?:'m| am) (?:saving (?:up )?for|training for|working towards?) (.{3,100})$/i.exec(s) || /^i (?:want|plan|intend) to (.{4,90} (?:by|before) .{3,30}|.{4,90} (?:this|next) year)$/i.exec(s); return m && !VAGUE.test(m[1]) ? { key: `goal:${low(m[1]).split(' ').filter((w) => w.length > 3 && !/^(?:from|with|this|next|year|before|about|month|january|february|march|april|june|july|august|september|october|november|december)$/.test(w)).slice(0, 2).join('-')}`, kind: 'note', goal: true, text: /goal/i.test(s) ? s : `My goal is to ${/^i(?:'m| am)/i.test(s) ? (/saving/i.test(s) ? 'save for ' : 'work on ') : ''}${m[1]}`, date: true } : null; },
  // likes and dislikes: a real thing, not "it"
  (s) => { const m = /^i (?:really |absolutely |just )?(prefer|like|love|hate|enjoy|can'?t stand|don'?t like|do not like|don'?t eat|don'?t drink|never eat|never drink) (.{3,80})$/i.exec(s); if (!m || VAGUE.test(m[2]) || /\b(?:today|tonight|right now|this (?:one|song|idea|morning))\b/i.test(m[2])) return null; const o = low(m[2]).replace(/^(?:the|a|an|to|my) /, ''); return { key: `pref:${o.split(' ').slice(0, 3).join(' ')}`, kind: 'pref', text: s }; },
  // too private to keep on his silence: only a plain "I am / I have / my ... is" about himself
  (s) => { const k = secretKind(s); return k && /^(?:i(?:'m| am| was| have| had| got| take| make| earn| owe| voted| broke|'ve)|my|we (?:broke|are|got))\b/i.test(s) && s.split(' ').length <= 24 ? { key: `${k}:${low(s).slice(0, 40)}`, kind: 'fact', text: s, ask: k } : null; },
];
const split = (t) => clean(t).replace(/\?\s+/g, '?\n').split(/(?:[.!;]+(?=\s|$)|\n)\s*|, (?:and |but |so )(?=(?:i|my)\b)| (?:and|but) (?=(?:i|my) (?:\w+ ){1,2})/i).map((x) => x.trim()).filter(Boolean);
/** what one message tells about him, sentence by sentence */
export function learn(text, now) {
  const t = clean(text); if (!t || t.length > 600 || hasSecret(t) || KEEPS.test(t)) return []; const out = [], at = Number(now) || Date.now();
  for (const raw of split(t)) {
    const s = cap(raw.replace(LEAD, '').replace(/[,;: ]+$/, '')); if (s.length < 6 || s.length > 160 || NOT.test(raw) || (t.trim().endsWith('?') && raw === split(t).pop()) || (/["]/.test(raw))) continue;
    let hit = null; for (const f of P) { const x = f(s); if (x) { hit = x; break; } } if (!hit) continue; if (hit.soft && NOT.test(s)) continue;
    if (ORDER.test(s) && !hit.soft && hit.key !== 'style' && hit.key !== 'name') continue; if (OWN.test(s) && !/^(?:rel|date|style|name|payday)/.test(hit.key) && !hit.goal) continue;
    const ask = hit.ask || secretKind(s), d = hit.date ? dueIn(hit.key === 'payday' && /\bevery (?:other|second)|bi-?weekly/i.test(s) ? (/\bnext\b(.+)$/i.exec(s) || ['', ''])[1] : s, at) : null, x = { text: val(hit.text, 160), kind: hit.kind, key: hit.key, ...(hit.who ? { who: hit.who } : {}), ...(ask ? { ask } : {}), ...(d && !/\bevery\b(?! other)/i.test(s) ? { due: d.day } : {}), ...(hit.goal ? { goal: true } : {}) };
    if (!out.some((y) => y.key === x.key)) out.push(x);
  }
  return out.slice(0, 4);
}
/** the message only tells: no question and no order anywhere in it */
export const isTell = (t) => { const l = split(t); return l.length > 0 && !KEEPS.test(clean(t)) && !/\?\s*$/.test(String(t)) && l.every((s) => { const x = s.replace(LEAD, ''); return !NOT.test(s) && (!ORDER.test(x) || /^(?:please )?(?:call me|make (?:it|your)|give me (?:more|long))/i.test(x)); }); };
/** the key of a line that is already kept (so a new line can take its place) */
export const keyOf = (text) => { const x = learn(text, 0)[0]; return x ? x.key : ''; };

/* ------------------------------------------------------------------------------------------------ and what the rest of JARVIS does with it */
const WD = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'], live = (items) => (Array.isArray(items) ? items : []).filter((x) => x && x.text).slice().sort((a, b) => (b.u || b.t || 0) - (a.u || a.t || 0)), find = (items, key) => live(items).find((x) => keyOf(x.text) === key);
const minOf = (s, pm) => { const m = /^(\d{1,2})(?::(\d\d))? ?([ap])?/i.exec(s); if (!m) return null; let h = +m[1] % 12; const p = m[3] ? m[3].toLowerCase() === 'p' : pm != null ? pm : +m[1] === 12; if (+m[1] > 12) return +m[1] * 60 + +(m[2] || 0); return (h + (p ? 12 : 0)) * 60 + +(m[2] || 0); };
/** "I work Monday to Friday 9 to 5" -> { days: [1,2,3,4,5], a: 540, b: 1020 }: only with days and both hours, never guessed */
export function workOf(items) {
  const x = find(items, 'work.hours'); if (!x) return null; const s = x.text.toLowerCase(), h = new RegExp(`(${TIME})\\s*(?:to|until|till|-)\\s*(${TIME})`).exec(s); if (!h) return null; const rng = /\b(sun|mon|tue|wed|thu|fri|sat)[a-z]* (?:to|through|thru|until|-) (sun|mon|tue|wed|thu|fri|sat)/.exec(s); let days = [];
  if (rng) { for (let i = WD.indexOf(rng[1]), n = 0; n < 7; n++, i = (i + 1) % 7) { days.push(i); if (i === WD.indexOf(rng[2])) break; } } else if (/\bweekdays\b/.test(s)) days = [1, 2, 3, 4, 5]; else if (/\bweekends\b/.test(s)) days = [0, 6]; else days = WD.map((w, i) => (new RegExp(`\\b${w}(?:s|nes|rs|ur)?day`).test(s) ? i : -1)).filter((i) => i >= 0);
  if (!days.length) return null; const am = /a\.?m|p\.?m/i, A = minOf(h[1], am.test(h[1]) ? null : +h[1].split(':')[0] < 6 ? true : +h[1].split(':')[0] === 12), B = minOf(h[2], am.test(h[2]) ? null : +h[2].split(':')[0] <= 11 && (A == null || (+h[2].split(':')[0] % 12) * 60 <= A)); return A != null && B != null && B > A ? { days: [...new Set(days)].sort(), a: A, b: B, text: x.text } : null;
}
export const goalsOf = (items) => live(items).filter((x) => /^goal:/.test(keyOf(x.text))).slice(0, 3).map((x) => ({ id: 'mem-' + (x.id || low(x.text).slice(0, 12)), title: cap(x.text.replace(/^(?:my (?:big |main |next )?goal (?:is|for .{3,14} is)|the goal is) (?:to )?/i, '')), deadline: x.due || '', done: false, next: '', told: true }));
export const homeOf = (items) => { const x = find(items, 'home'), m = x && /^i live (?:in|near) ([A-Z][^,.\d]{1,40})/i.exec(x.text); return m ? m[1].trim() : ''; };
export default learn;
