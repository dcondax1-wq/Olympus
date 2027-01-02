// TOO BIG FOR A PANEL -> A CLEAR ORDER TO CLAUDE (MAKE, 2027-01-01). "Add a login to the planner page" becomes: what he said, word for word; which page; why, only when he said why; how he sees on his phone that it is done; what must stay.
// It is written into his own job box (../jobs.js: his private vault, or this phone until the vault is connected) and into the engine's list (core/tools_make.py). Nothing else leaves; Claude reads the box. Saying the sentence is his yes to writing it down.
//   orderOf(text, { page, today, rooms }) -> { title, what, why, done: [3 to 5 lines], text, where, said, day } | null        rooms = window.OLY_ROOMS when the page has it
//   hand(order, { jobs, OS }) -> { text, say, links, intent: 'make_order' }            orders(text, { jobs, storage }) -> his "what did I order", "is the login done" as a reply of jobs.js, or null
// The fixed words below hold no word that jobs.js reads as a trade or as sending ("post", "pay", "call", "order", "bots", "accounts"): it reads the whole order, and only HIS words may make it refuse.
// Tests: node tests/test_p0101_make_mind.mjs
import { BOTS } from '../safety1.js';
/** what nobody does for him, in any form of the word; a page named after it ("open the bots page", "close the accounts tab") is fine. mind.js uses it for made steps, jobs.js has its own on top */
const SPOT = String.raw`(?!\s+(?:page|tab|hub|screen|list|center|details|journal|desk|view|panel|card|chart|room|news|videos?|plan|counter|report)\b)`;
export const HANDS = new RegExp([String.raw`\b(?:buy|sell|arm|re-?arm|disarm|flatten|place|enter|size up|double)(?:s|ing)?\b.*\b(?:trades?|orders?|positions?|contracts?|micros?|minis?|m?nq|m?es|bots?|${BOTS}|accounts?|evals?|strateg\w+)\b${SPOT}`, String.raw`\bclos(?:e|es|ing)\b.*\b(?:trades?|orders?|positions?|contracts?)\b${SPOT}`, String.raw`\b(?:go(?:es|ing)? (?:long|short)|short(?:s|ing)? (?:the |\d+ |some )?(?:m?nq|m?es|nasdaq|futures)|ninja ?trader|tradovate|rithmic)\b`,
  String.raw`\b(?:start|stop|restart|pause|resume|unpause|enable|disable|activate|run|lift|switch|turn)(?:e?s|ing)?\s+(?:(?:on|off|up|back|the|my|all|both)\s+)*(?:\w+\s+)?(?:trading|bots?|strateg\w+|entries|${BOTS}|keep-?alive)\b${SPOT}`].join('|'), 'i');
const flat = (s) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]+/g, ' ').replace(/\s+/g, ' ').trim(), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1), end = (s) => s.replace(/[\s.!?,;:]+$/, ''), cut = (s, n) => (s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…');
const HEY = /^(?:(?:hey|hi|ok|okay|yo|please|jarvis|alright|so|and|also|now|sir)\b[\s,.!]*)+/i, ASKS = /^(?:(?:can|could|would|will) you (?:please |maybe |just )?|(?:i|we)(?:'d| would)? (?:really )?(?:want|need|like|love) you to |(?:have|get|ask|tell|let) claude (?:to )?|let(?:'s| us) |go (?:ahead )?and )/i;
const WHY = /[,;]?\s+(?:because|cause|cuz|so that|in order to|so (?=(?:i|we|it|they|he|she|my)\b)|since (?=(?:i|it|we|they|my|that)\b)|otherwise)\s*(.+)$/i;
const VERB = 'add|put|build|make|create|give|change|turn|move|rename|fix|repair|improve|remove|delete|take|drop|hide|show|let|teach|have|connect|link|replace|redo|redesign|rebuild|speed|clean|sort|split|merge|set|write|update|allow|stop|start|keep|bring|design|include|use|switch|swap|open|read|play|track|save|support|combine|highlight|draw|expand|simplify|translate|merge|group|reorder|animate|center|shrink|enlarge|restore|extend|finish|test|check|import|export|sync|lock|protect';
const QUESTION = /^(?:what|who|when|where|why|how|which|is|are|was|were|does|do|did|has|have i|am|should)\b/i, PLACE = String.raw`(?:page|screen|dashboard|tab|hub|room|app|panel|site|board|desk|menu)`;

/** every page and every area of the one map -> [{ name, href from the site root }] */
function pages(rooms) {
  const list = (x) => (Array.isArray(x) ? x : x && Array.isArray(x.rooms) ? x.rooms : null), A = (list(rooms) || list(globalThis.OLY_ROOMS) || []).filter((a) => a && Array.isArray(a.items)), at = (h) => (/^\.\.\//.test(h) ? h.replace(/^(?:\.\.\/)+/, '') : `renaissance/${h}`);
  const L = A.flatMap((a) => a.items.map((i) => ({ name: flat(i.t), href: at(flat(i.href)) }))).filter((i) => i.name); for (const a of A) if (a.items[0] && !L.some((i) => i.name.toLowerCase() === flat(a.name).toLowerCase())) L.push({ name: flat(a.name), href: at(flat(a.items[0].href)).split('#')[0] }); return L;
}
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** the page he names -> { name, href, or: another one he may mean } | null */
export function pageOf(text, rooms, here) {
  const R = pages(rooms), low = flat(text).toLowerCase(), has = (rx) => new RegExp(rx, 'i').test(low), found = (i, or = '') => ({ name: i.name, href: i.href, or });
  const full = R.filter((i) => has(`(?:^|[^a-z0-9])${esc(i.name.toLowerCase())}(?:[^a-z0-9]|$)`)).sort((a, b) => b.name.length - a.name.length).find((i) => i.name.includes(' ') || has(`\\b${esc(i.name.toLowerCase())} ${PLACE}\\b`)); if (full) return found(full);          // "the heartbeat of ..." is no page, "the heartbeat page" is
  if (here && has(String.raw`\bthis (?:page|screen|one|dashboard)\b|\bhere\b`)) { const h = flat(typeof here === 'object' ? here.name || here.href : here), i = R.find((x) => x.name.toLowerCase() === h.toLowerCase() || h.split(/[?#]/)[0].endsWith(x.href.split(/[?#]/)[0])); return i ? found(i) : { name: cut(h, 60), href: '', or: '' }; }
  if (has(String.raw`\bhome ?(?:page|screen)\b`)) return { name: 'Home', href: '', or: '' };
  if (has(String.raw`\b(?:the|this|my) (?:whole |entire )?(?:web)?site\b|\bevery page\b|\ball (?:the |my )?pages\b`)) return { name: 'The whole site', href: '', or: '' };
  const m = new RegExp(`\\b(?:the|my|our|on|in|to|of) ((?:[a-z0-9&'-]+ ){1,3}?)${PLACE}\\b`, 'i').exec(low), said = m ? m[1].trim().replace(/^.*\b(?:the|my|our|on|in|to|of|a|an)(?:\s+|$)/, '') : '';
  if (said && !/^(?:this|that|same|whole|new|other|first|every|front|main|web|phone|lock)$/.test(said)) { const W = said.split(' ').filter((w) => w.length > 1), fit = R.filter((i) => W.every((w) => i.name.toLowerCase().split(/\W+/).includes(w))); return fit.length ? found(fit[0], fit[1] ? fit[1].name : '') : { name: cap(said), href: '', or: '' }; }
  const one = R.find((i) => !i.name.includes(' ') && has(`\\b(?:the|my|to|on|in|with) ${esc(i.name.toLowerCase())}(?:$|[.,;!?]| (?:should|needs?|to|with|show|so|because)\\b)`)); if (one && one.name !== 'JARVIS') return found(one);
  return /\b(?:jarvis|you|your|yourself)\b/i.test(flat(text).replace(/^(?:hey |ok |okay )?jarvis\b[\s,.!]*/i, '').replace(HEY, '').replace(ASKS, '')) ? { name: 'JARVIS', href: 'renaissance/more.html', or: '' } : null;
}

/** "change the planner so it shows two weeks": what follows "so it" is the wish, not the reason */
const SOIT = /^(?:change|make|fix|update|improve|redo|redesign|let|have) ((?:the|my|your) [\w &'-]+?) so(?: that)? (?:it|that) (?:can |will |should |would )?([a-z]+) (.+)$/i, base = (v) => ({ has: 'have', is: 'be', does: 'do', goes: 'go' }[v.toLowerCase()] || v.toLowerCase().replace(/([^s])s$/, '$1'));
/** his sentence as a short headline that starts with what is to be done */
function headline(said) {
  const t0 = end(said.replace(HEY, '').replace(ASKS, '').replace(HEY, '')); let m = SOIT.exec(t0); if (m) return `Make ${m[1]} ${base(m[2])} ${m[3]}`; const t = t0.replace(WHY, '');
  if ((m = /^(?:it (?:would|'d) be (?:nice|cool|great|good|better) if|i wish(?: that)?) (.+)$/i.exec(t))) return `Make it so: ${m[1]}`;
  if ((m = /^(?:i|we)(?:'d| would)? (?:really )?(?:want|need|like|love|wish) (?:that |for )?(jarvis|him|the [\w' -]+?|my [\w' -]+?) (?:to|could|can|would) (.+)$/i.exec(t))) return `Make ${/^(?:him|jarvis)$/i.test(m[1]) ? 'JARVIS' : m[1]} ${m[2]}`;
  if ((m = /^(?:i|we)(?:'d| would)? (?:really )?(?:want|need|like|love)(?: to have| to see)? (?!to\b)(.+)$/i.exec(t))) return `Add ${m[1]}`;
  if ((m = /^(?:i|we)(?:'d| would)? (?:want|need|like|love) to (?:be able to )?(.+)$/i.exec(t))) return `Make it possible to ${m[1]}`;
  if ((m = /^(?:jarvis|you|he) (?:should|must|needs? to|has to|have to|could) (?:be able to )?(.+)$/i.exec(t))) return `Make JARVIS ${m[1]}`;
  if ((m = /^(?:the|my) .+? (?:should|must|needs? to|has to) (.+)$/i.exec(t))) return `Make ${t.replace(/\s(?:should|must|needs? to|has to)\s/i, ' ')}`;
  if ((m = /^((?:the|my) .+?) needs? (.+)$/i.exec(t))) return `Give ${m[1]} ${m[2]}`;
  return new RegExp(`^(?:${VERB})\\b`, 'i').test(t) ? t : `Build this: ${t}`;
}

/** how he sees it with his own eyes, 3 to 5 lines */
function proof(title, where) {
  const t = title.toLowerCase(), name = !where ? '' : where.name === 'Home' ? 'the home page' : where.name === 'The whole site' ? 'the site' : where.name, at = `Open ${name || 'its page'} on your iPhone`, L = [], gone = /^(?:remove|delete|drop|hide|take)\b/.test(t); let m;
  const thing = (s) => end(s.replace(new RegExp(`\\s+(?:to|on|in|into|onto|from|at|of)\\s+(?:the |my |this |that )?[\\w&' -]*${PLACE}\\b.*$`, 'i'), '').replace(where ? new RegExp(`( next)?\\s+(?:to|on|in|into|onto|from)\\s+(?:the |my )?${esc(where.name)}$`, 'i') : /$^/, (m, next) => (next ? m : '')).replace(/\s+(?:here|there)$/i, ''));
  if (gone) L.push(`${at}: ${thing(title.replace(/^\w+\s+(?:away |out |off )?/, '')) || 'it'} is gone.`);
  else if (/^(?:fix|repair)\b/.test(t)) L.push(`${at} and do again what went wrong: it works now, three times in a row.`);
  else if ((m = /^(?:make jarvis|teach jarvis(?: to| how to)?|teach yourself(?: to| how to)?) (.+)$/i.exec(title))) L.push(`Say "Jarvis, ${end(m[1])}": he does it. Then say it in two other ways: he does it again.`);
  else if (/^(?:add|put|build (?!this:)|create|include|design|give)\b|^make (?:me )?an?\b/.test(t)) L.push(`${at}: ${thing(title.replace(/^(?:(?:make|build|create|design|add|put) me|make|give (?:the |my )?[\w' -]+?(?= an? )|\w+)\s+/i, '')) || 'the new part'} is there and works when you tap it.`);
  else if ((m = /^make (?:the |my |this )?[\w&' -]+? (show|say|have|open|load|play|use|look|read|sort|count|keep|start|stop|be)\b (.+)$/i.exec(title))) { const v = m[1].toLowerCase(); L.push(`${at}: it ${{ have: 'has', be: 'is' }[v] || `${v}s`} ${end(m[2])}.`); }
  else L.push(`${at} and look for this: "${cut(title.replace(/^(?:build this|make it so): /i, ''), 90)}". It is so now.`);
  if (/\b(?:log ?in|password|passcode|lock|face id|pin)\b/.test(t)) L.push('A wrong code keeps you out, the right one lets you in, and a new visit asks again.');
  else if (/\b(?:e-?mails?|inbox|messages?|mail)\b/.test(t)) L.push('Your mailbox looks the same afterwards: nothing is answered, moved or gone by itself.');
  else if (/\b(?:shows?|numbers?|chart|graph|data|price|yesterday|history|stats?|score|balance|total)\b/.test(t) && !gone) L.push('Every number has its day and time beside it and is the same as in its source.');
  else if (/\b(?:loud|voice|sound|speak|song)\b/.test(t)) L.push('You hear it on your iPhone with the sound on, and "stop" ends it at once.');
  L.push('It fits your iPhone: nothing is cut off and every button is big enough for your thumb.', `Close it and open it again: ${gone ? 'it stays gone' : 'it is still so'}.`); if (name && name !== 'JARVIS') L.push(`Everything else that was on ${name} before is still there.`);
  return L.slice(0, 5);
}
const STAY = 'trading stays off, nothing goes out and no money moves by itself, what is private stays private (the site is public), and every other part works as before';
const today_ = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date());

export function orderOf(text, { page, today, rooms } = {}) {
  const said = cut(flat(text), 500), core = end(said.replace(HEY, '').replace(ASKS, '').replace(HEY, '')); if (core.split(' ').length < 2 || core.length < 6 || (QUESTION.test(core) && (/\?$/.test(said) || !/^(?:when|where)\b.*\b(?:should|must|make|show|needs?)\b/i.test(core)))) return null;
  const w = SOIT.test(core) ? null : WHY.exec(end(said)), why = w ? cap(end(flat(w[1]))) : '', title = cap(cut(headline(said), 110)), where = pageOf(said, rooms, page), done = proof(title, where), day = /^\d{4}-\d\d-\d\d$/.test(today || '') ? today : today_();
  const place = where ? `${where.name}${where.href ? ` (${where.href})` : ''}${where.or ? `; he may also mean ${where.or}` : ''}` : 'not named; pick the page where he would look for it and say which', what = `${title}. He said: "${said.replace(/"/g, "'")}" Where: ${place}.`;
  return { title, what, why, done, where: where ? where.name : '', said, day, text: `${title}.\nHe said: "${said.replace(/"/g, "'")}"\nWhere: ${place}.\n${why ? `Why: ${why}.\n` : ''}Done when: ${done.map((d, i) => `${i + 1}. ${d}`).join(' ')}\nMust stay: ${STAY}.` };
}

const wait = (p, ms) => { let t; return Promise.race([Promise.resolve().then(p).catch(() => null), new Promise((ok) => { t = setTimeout(ok, ms, null); })]).finally(() => clearTimeout(t)); };
// jobs.js does not take "have Claude what/is/when ..." as work, so such a headline gets a verb in front
const forBox = (t) => (/^(?:what|how|why|who|when|where|if|whether|about|is|are|does|did)/i.test(t) ? `build this: ${t}` : t);
export async function hand(order, { jobs, OS } = {}) {
  const no = (text) => ({ text, say: text, links: [], intent: 'make_order', private: true }); if (!order || !order.text) return no('Tell me in one sentence what it should do, and I write it down for Claude.');
  if (HANDS.test(order.said || order.title)) return { ...no('Not that one. Nobody but you touches a trade, a size or a bot, so I do not hand it on.'), intent: 'hands' };
  const box = jobs || (await import('../jobs.js?v=3')).createJobs(); let r = await wait(() => box.ask(`have Claude ${forBox(flat(order.text))}`), 12000);
  if (r && r.intent === 'hands') { const own = await wait(() => box.ask(`have Claude ${forBox(order.title)}`), 12000); if (!own || own.intent === 'hands') return { ...no(r.text), say: r.say || r.text, intent: 'hands' }; r = own; }          // it was a word of a page's name, not his
  if (!r || !r.text) return { ...no(`I could not write it down just now. Tap the button and Claude starts on it: ${order.title}.`), links: [{ href: 'https://claude.ai/new?q=' + encodeURIComponent(order.text.slice(0, 1500)), label: 'Open Claude with this' }] };
  if (OS && typeof OS.run === 'function') await wait(() => OS.run('make_wish', { title: order.title, what: order.what, why: order.why, done: order.done }), 5000);          // his own list in the engine; without it the box alone is enough
  if (/^Claude already has/.test(r.text)) return { ...no(r.text), links: r.links || [] };
  const head = /^Handed/.test(r.text) ? 'Handed to Claude' : 'Written down for Claude', tail = (/(?:He reads his box|It stays on this phone|There is no connection)[\s\S]*$/.exec(r.text) || [''])[0], text = `${head}: ${order.title}. ${tail}`.trim();
  return { text: `${text}\nYou see that it is done when:\n${order.done.map((d, i) => `${i + 1}. ${d}`).join('\n')}`, say: `${head}: ${order.title}. ${(/^.*?[.](?= |$)/.exec(tail) || [''])[0]}`.trim(), links: r.links || [], intent: 'make_order', private: true };
}

const MINE = /^(?:what|which(?: \w+)?)(?: all)? (?:did|have|had) i (?:order|ordered|ask(?:ed)? (?:claude|you) (?:for|to (?:build|make)))\b(?!.*\b(?:amazon|online|from|food|eat|lunch|dinner)\b)|^(?:show|list|read)(?: me)? (?:my |the |all )*(?:feature |open )?orders(?: (?:for|to) (?:claude|jarvis))?\W*$/i, READY = /^(?:is|are|did|has|have)\b (?:claude (?:finish\w*|build|built|do|done|make|made) )?(?:the |my |that )?(.+?)\b(?: (?:is|are|been|get|got))?(?: (?:done|finished|ready|built|made|there|live|in))?(?: yet| already| now)?\W*$/i;
/** jobs.js answers "what is Claude working on" and "how is the login job going"; these are the ways he says it about an order. null = there is no such order */
export async function orders(text, { jobs, storage } = {}) {
  const t = flat(text).replace(HEY, ''), ls = storage || globalThis.localStorage; let L = []; try { L = (JSON.parse(ls.getItem('jarvis.jobs')) || []).filter((j) => j && !j.off); } catch (e) { L = []; } if (!L.length || !jobs) return null;
  if (MINE.test(t)) { const r = await jobs.ask('what is Claude working on?'), T = L.map((j) => end(String(j.words || '').split(/\.?\s*(?:He said:|Where:)/)[0]).replace(/^build this: /i, '')).filter(Boolean), s = `${T.length === 1 ? 'One order waits for Claude' : `${T.length} orders wait for Claude`}: ${T.slice(-5).map((x) => cut(x, 70)).join('; ')}.${T.length > 5 ? ` And ${T.length - 5} older.` : ''}`; return T.length && r && r.text ? { ...r, text: s, say: s } : r; } const m = READY.exec(t); if (!m || !/\b(?:done|finished?|ready|built|build|made|live|yet|already)\b/i.test(t)) return null;
  const W = m[1].toLowerCase().split(/\W+/).filter((w) => w.length > 3 && !/^(?:page|this|that|done|ready|order|claude|with|your|been|finished)$/.test(w)), hit = W.filter((w) => L.some((j) => String(j.words || '').split(/He said:/)[0].toLowerCase().includes(w))); return hit.length ? jobs.ask(`how is the ${hit.join(' ')} job going?`) : null;
}
