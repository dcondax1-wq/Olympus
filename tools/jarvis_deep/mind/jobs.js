/* JARVIS in the Claude app: what he wants DONE, and several of it in one sentence (2027-01-02). Free: no model reads this, so "add milk to my list" costs nothing of his plan.
 *   split(q)   "make me a flyer, put the printer on my list and tell me who won" -> [{ kind, q }, ...] or null (one thing, or only questions: one call answers those together)
 *   list(q)    his own list: { do: add | done | drop | show, text, date, time }
 *   write(q)   { do: event | page | draft, ... }: something that leaves the page; it is only ever offered, his yes writes it
 *   week(q)    { do: plan | show, days, next }
 * Pure; test: tests/test_night0102_appmind_jobs.mjs */
import { norm } from './route.js';
import { when } from './when.js';
const strip = (q) => String(q || '').trim().replace(/^(?:(?:hey|ok|okay|so|and|also|then|please|jarvis|now|can you|could you|will you|would you|i want you to|i need you to|go ahead and)[, ]+)+/i, '').replace(/[,.!?\s]*(?:\b(?:please|jarvis|thanks|thank you)\b[,.!?\s]*)*$/i, '');
const LIST = '(?:(?:my|the|our) )?(?:to.?do(?:s| list)?|task list|tasks|(?:grocery |groceries |shopping )?list|check ?list)', THIS = '(?:it|that|this|these|those|them|all of (?:it|that|them)|(?:the|this|that|your|my) (?:last )?(?:answer|report|plan|week|text|list|research|summary|recipe|idea|ideas|email|mail|letter|table|notes?|page|whole thing))';

export function list(q, now, tz) {
  const s = strip(q); let m; const T = (x) => { const w = when(x, now, tz), t = w.rest.replace(/^(?:to |that i (?:need|have) to )/i, '').replace(/,? and remind me$/i, '').replace(/^["']|["']$/g, '').trim(); return { text: t ? t[0].toUpperCase() + t.slice(1) : '', date: w.date, time: w.time }; };
  if (new RegExp(`^(?:what(?:'s| is| are)? (?:still |left )?on|show(?: me)?|read(?: me)?|open|check) ${LIST}(?: again| for today| today)?$|^my (?:list|to.?dos?)$`, 'i').test(norm(s))) return { do: 'show' };
  if ((m = new RegExp(`^(?:add|put|write|note|stick|throw|get)\\s+(.{2,200}?)\\s+(?:to|on|onto|in|into|down on)\\s+${LIST}\\b(.*)$`, 'is').exec(s))) { if (/\b(?:reading|watch|guest|play|email|mailing|price|wish|contact)\s+list\b|\b(?:to.?do|list|tasks?)\s+(?:page|app|panel|screen|website|feature)\b/i.test(s)) return null; if (new RegExp(`^${THIS}$`, 'i').test(m[1].trim())) return { do: 'add', it: true, ...T(m[2] || ''), text: '' }; return { do: 'add', ...T(`${m[1]} ${m[2] || ''}`.trim()) }; }
  if ((m = new RegExp(`^(?:add|create|make|new|put down)\\s+(?:me )?(?:a |an )?(?:new )?(?:task|to.?do|reminder)\\s*(?::|,|to|called|that says|about|for)?\\s+(.{2,200})$`, 'is').exec(s)) && !/^(?:list|app|page|tracker|website|dashboard|panel|widget|feature|template)\b/i.test(m[1])) { const x = T(m[1]); return x.text ? { do: 'add', ...x } : null; }
  if ((m = /^remind me (?:to|about|that)\s+(.{2,200})$/is.exec(s)) || (m = /^remind me\s+((?:today|tonight|tomorrow|on|at|next|in the)\b.{2,200})$/is.exec(s))) { const x = T(m[1]); return x.text && !/^(?:how|what|who|why|when|where)\b/i.test(x.text) ? { do: 'add', remind: true, ...x } : null; }
  if ((m = new RegExp(`^(?:tick|check|cross)(?: off)?\\s+(.{2,120}?)(?:\\s+off)?(?:\\s+(?:from|on|off)?\\s*${LIST})?$|^mark\\s+(.{2,120}?)\\s+(?:as )?(?:done|finished|complete)$`, 'i').exec(s)) && (m[2] || /\boff\b|\blist\b/i.test(s))) return { do: 'done', text: (m[1] || m[2]).replace(/^off\s+|\s+(?:off|from|on)$/gi, '') };
  if ((m = new RegExp(`^(?:take|remove|delete|drop|scratch)\\s+(.{2,120}?)\\s+(?:off|from)\\s+${LIST}$`, 'i').exec(s))) return { do: 'drop', text: m[1] };
  return null;
}

const DAYW = "(?:every )?(?:today|tonight|tomorrow|(?:sun|mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?)(?:day)?s?|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \\d{1,2}|\\d{1,2}/\\d{1,2}|next week|every (?:day|week|month|morning|weekday))", HOUR = "(?:\\b(?:at|from) \\d{1,2}\\b|\\b\\d{1,2}(?::\\d\\d)? ?[ap]\\.?m\\b|\\bnoon\\b)";
const CAL = new RegExp(`^(?:put|add|save|enter|write|copy|move|create|make|schedule|block|set|book|get)\\b.*\\b(?:(?:on|in|to|into|onto|for) )?(?:my |the |our )?(?:notion |google )?calendar\\b`, 'i'), EV = new RegExp(`^(?:schedule|add|create|set up|put in|block(?: off| out)?|book me|pencil in)\\b.*\\b(?:${DAYW}|${HOUR})`, 'i'), EVNOUN = /\b(?:appointments?|meetings?|events?|calls? with|sessions?|time|hours?|lunch|dinner|coffee|dentist|doctor|haircut|gym|interview|visit)\b/i;
const EARLY = new RegExp(`^(?:on |this |next )?${DAYW}(?: (?:at|from) [\\d:apm. ]+)?,? (?=(?:put|add|schedule|block|create|set)\\b)`, 'i');      // "every monday at 9 add gym to ..."
export function write(q, now, tz) {
  const s = strip(q).replace(EARLY, ''), t = norm(s); let m; if (/\?$/.test(t) && !/^(?:put|add|save|schedule|block)\b/.test(t)) return null;
  if (/\b(?:delete|remove|cancel|clear|move|reschedule)\b.*\b(?:from|on|in) (?:my |the )?(?:notion |google )?calendar\b|^(?:cancel|reschedule|move) (?:my|the) .*\b(?:appointment|meeting|event)\b/.test(t) && !/^move (?:it|that|this) (?:to|on|into) my calendar/.test(t)) return { do: 'never', what: 'calendar' };
  if (/^(?:delete|remove|clear|edit|change)\b.*\bnotion\b/.test(t)) return { do: 'never', what: 'notion' };
  if ((CAL.test(t) && !/^(?:make|create|set)\b.*\bcalendar (?:app|page|widget|website|template|for)\b|\bcalendar (?:to|on|in) (?:the|my|this|that) (?:web ?site|page|app|site|deck|plan)\b/.test(t) && !/^(?:make|create) (?:me )?(?:a|an) (?:\w+ ){0,3}calendar$/.test(t)) || (EV.test(t) && (EVNOUN.test(t) || /^block\b/.test(t)) && !/\b(?:list|to.?do|website|page|post|feature|panel|section)\b/.test(t))) return { do: 'event', it: new RegExp(`^\\w+ ${THIS}\\b`, 'i').test(s), ...when(strip(q), now, tz) };
  if ((m = new RegExp(`^(?:save|put|send|add|copy|write|store|keep|drop)\\s+${THIS}\\s+(?:down )?(?:to|in|into|on|as a page in|as a note in)\\s+(?:my |a )?(?:new )?notion\\b(?:\\s+(?:page|note|doc))?(?:\\s+(?:called|named|titled)\\s+(.{2,100}))?$`, 'i').exec(s))) return { do: 'page', it: true, title: m[1] || '' };
  if ((m = /^(?:write|make|add|create|save|put|take)\s+(?:down\s+)?(?:a |an )?(?:new )?(?:quick )?(?:(?:note|page) )?(?:in|to|into|on) (?:my )?notion(?: (?:page|note))?\s*(?::|,|that says|saying|that|-)\s*(.{3,6000})$/is.exec(s)) || (m = /^(?:note|new note|page) (?:in|for) (?:my )?notion\s*[:,-]\s*(.{3,6000})$/is.exec(s))) return { do: 'page', text: m[1].trim() };
  if ((m = /^((?:write|make|create|draft|plan|put together|build|research)\s+.{6,400}?)\s*,?\s+(?:and (?:then )?(?:save|put|store|write) it (?:in|to|into|on)|(?:in|into|to|as a page in)) (?:my )?notion(?: page)?$/i.exec(s))) return { do: 'page', ask: m[1] };
  if (new RegExp(`^(?:save|put|store|keep|make)\\s+${THIS}\\s+(?:as|in|into|to)\\s+(?:a |my |the )?(?:gmail )?(?:e-?mail )?drafts?\\b(?: (?:in|on) gmail)?$`, 'i').test(s)) return { do: 'draft', it: true };
  return null;
}

/** "what is on my calendar tomorrow", "am i free friday at 3", "when is my next appointment": read, never a call to Claude -> { do: 'day' | 'free' | 'next', date, time, end, n } */
export function look(q, now, tz) {
  const s = strip(q), t = norm(s); if (t.split(' ').length > 13 || /\b(?:and|because|so that|why|how|prepare|should|suggest|e-?mail|inbox)\b/.test(t)) return null; const w = when(s, now, tz), n = /\b(?:this|next|the|my) week\b/.test(t) ? 7 : /\bweekend\b/.test(t) ? 2 : 1, x = { date: w.date, time: w.time, end: w.end, n, week: n === 7, weekend: n === 2, next: /\bnext week(?:end)?\b/.test(t) };
  if (/^(?:when(?:'s| is)|what(?:'s| is)) my next (?:appointment|meeting|event|call)$/.test(t)) return { ...x, do: 'next' }; if (/^(?:am i|do i have time|are we) ?(?:free|busy|available|open)?\b/.test(t) && /\b(?:free|busy|available|time)\b/.test(t) && (w.date || n > 1)) return { ...x, do: 'free' };
  const NOUN = /\b(?:calendar|agenda|appointments?|meetings?)\b|\bmy schedule\b/;
  return NOUN.test(t) && /^(?:what(?:'s| is| do i have| have i got)?|whats|show(?: me)?|read(?: me)?|check|open|anything|do i have (?:anything|something|any (?:meetings?|appointments?|events?|calls?))|any (?:meetings?|appointments?|events?|calls?)|what (?:meetings?|appointments?|events?) do i have)\b/.test(t) && !/\b(?:add|put|make|create|delete|with|about)\b/.test(t) ? { ...x, do: 'day' } : null;
}

/** plan his days; or show the plan that stands */
export function week(q) {
  const t = norm(strip(q)); const W = '(?:week(?:end)?|days?|tomorrow|today|monday|tuesday|wednesday|thursday|friday|saturday|sunday)';
  if (/^(?:show|open|read|what(?:'s| is| does)|how does)\b.*\b(?:my |the )(?:week plan|plan for (?:the |this |my )?week|week look\w*|week(?: again)?)$/.test(t) || /^(?:show me )?my week(?: plan)?$/.test(t)) return { do: 'show' };
  if (/\b(?:trip|vacation|travel|workout|gym|meals?|diet|study|training|content|marketing|wedding|party|lesson|program)\b.*\b(?:plan|schedule)\b|\b(?:plan|schedule)\b.{0,12}\b(?:trip|vacation|workouts?|meals?|lessons?|wedding|party|website|business)\b/.test(t) && !/\bmy (?:whole |entire )?(?:week|day)\b/.test(t)) return null;
  const go = new RegExp(`\\b(?:plan|organi[sz]e|map out|sort out|structure|lay out|arrange|(?:^|and |to |, )schedule)(?: me)?(?: out)? (?:my|the|this|next|our|for) (?:whole |entire |rest of (?:the|my|this) |next |coming |upcoming )*${W}\\b|^(?:plan|organi[sz]e) (?:tomorrow|today)\\b|^(?:make|give|build|write|create|draft)(?: me)? (?:a|an|my|the) (?:\\w+ ){0,2}(?:plan|schedule) for (?:my |the |this |next )?(?:whole |entire |coming )?${W}\\b|^(?:make|give|build|write|create)(?: me)? (?:a|my) (?:week(?:ly)?|daily|day) (?:plan|schedule)\\b`).test(t);
  if (!go || /^(?:how|what|why|when|where|who)'?s?\b|^(?:should|is|are|tips)\b/.test(t)) return null; const one = /\b(?:day|today|tomorrow)\b/.test(t) && !/\bweek/.test(t), end = /\bweekend\b/.test(t); return { do: 'plan', days: one ? 1 : end ? 2 : 7, next: /\bnext week\b/.test(t), tomorrow: one && /\btomorrow\b/.test(t), weekend: end };
}

/* ------------------------------------------------------------------ several jobs */
const VERB = '(?:add|put|remind|make|build|create|design|write|draft|plan|schedule|book|block|save|send|open|play|call|text|set|show|tell|find|look|search|research|remember|check|read|give|explain|compare|figure|tick|mark|take|start|translate|calculate|name|list|turn)', QW = "(?:what|what's|whats|who|who's|how|when|where|why|which|is|are|does|do|did|can i|should i|will)";
const CUT = new RegExp(`\\s*(?:[,;]\\s*(?:and\\s+)?(?:also\\s+)?(?:then\\s+)?|[.!?]\\s+(?:and\\s+|also\\s+|then\\s+|after that,?\\s+)*|\\s+and\\s+(?:also\\s+|then\\s+|please\\s+)*|\\s+then\\s+)(?=(?:${VERB}|${QW})\\b)`, 'i');
const MAKE = /^(?:make|build|create|design|write|draft|put together)\b.*\b(?:web ?sites?|landing page|page|dashboard|deck|slides?|presentation|flyer|poster|logo|menu|invoice|resume|cv|game|app|tracker|calculator|quiz|spreadsheet|business plan|budget|workout plan|meal plan|study plan|itinerary)\b/i, MEM = /^remember\s+(?:that|this)\b/i, MAILQ = /\b(?:my (?:e-?mail|inbox|mail|gmail|calendar|meetings?)|did anyone (?:e-?mail|write))\b/i, OWNWORDS = new RegExp(`^(?:${QW}|tell me|explain|find out|look up|compare|translate|calculate|research|write|draft|show me|give me)\\b`, 'i');
const ACTS = new RegExp(`^${VERB}\\b`, 'i');
export const kindOf = (p, now, tz) => (list(p, now, tz) ? 'list' : MEM.test(strip(p)) ? 'memory' : week(p) ? 'week' : write(p, now, tz) ? 'write' : MAKE.test(strip(p)) ? 'make' : MAILQ.test(p) ? 'mail' : 'ask');
export function split(q, now, tz) {
  let s = String(q || '').trim(); if (s.length > 900 || s.length < 16 || /```|\n.*\n/.test(s) || /:\s*["“]/.test(s)) return null; const P = []; for (let g = 0; g < 14; g++) { const m = CUT.exec(s); if (!m) break; if (m.index < 3) { P.push(s.slice(0, m.index + m[0].length)); s = s.slice(m.index + m[0].length); continue; } P.push(s.slice(0, m.index)); s = s.slice(m.index + m[0].length); } P.push(s);
  if (P.length < 2) return null; const out = []; const LONG = /^(?:write|tell|make up|draft)\b.*\b(?:stor(?:y|ies)|poem|song|e-?mail|letter|message|text|script|speech|joke|essay)\b/i;
  for (const p0 of P.map((x) => x.trim()).filter((x) => x && !/^(?:(?:ok(?:ay)?|so|then|and|also|well|now|hey|jarvis|please|yes|yeah|no|alright|cool)[,.! ]*)+$/i.test(x))) {
    const p = strip(p0), RM = /^remind me (?:at|on|by|in|tomorrow|tonight|today)\b/i.test(p) && !list(p, now, tz) ? p.replace(/^remind me /i, '') : '', L0 = out[out.length - 1];
    /* "add a task water the plants and remind me at 7", "i need to hit the bank, remind me at 5": the hour belongs to the thing before */
    if (RM && L0) { const nd = /^i (?:(?:have|need|got) to|gotta|must|should) (.{3,})$/i.exec(L0.q); if (L0.kind === 'list') { L0.q += ' ' + RM; continue; } if (nd) { L0.kind = 'list'; L0.q = `remind me ${RM} to ${nd[1]}`; continue; } }
    const k = kindOf(p, now, tz), L = out[out.length - 1]; if (!L) { out.push({ kind: k, q: p }); continue; }
    /* what belongs to the thing before: "a website ... and add a gallery", "remember that he likes tea and plays chess" */
    const glue = (k === 'ask' && (L.kind === 'ask' || !OWNWORDS.test(p) || L.kind === 'memory' || L.kind === 'mail')) || (LONG.test(strip(L.q)) && k === 'make') || (k === 'make' && L.kind === 'make' && !/\b(?:me )?(?:a|an)\b/i.test(p)) || (k === 'week' && L.kind === 'week');
    /* "my sister comes on friday, plan my week around it": what he tells first belongs to the job that follows */
    if (L.kind === 'ask' && ['week', 'write', 'make'].includes(k) && !OWNWORDS.test(L.q) && !ACTS.test(L.q)) { L.kind = k; L.q += ', ' + p; continue; }
    if (glue) L.q += (L.kind === 'ask' && OWNWORDS.test(p) ? ', and ' : ' and ') + p; else out.push({ kind: k, q: p });
  }
  if (out.length === 1 && out[0].kind === 'list' && /^remind me|\b(?:at|by) \d/.test(out[0].q)) return out;
  return out.length > 1 && out.length < 7 && out.some((x) => x.kind !== 'ask') ? out : null;
}
