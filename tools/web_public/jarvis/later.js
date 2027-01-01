// LATER (2027-01-01): JARVIS opens with what every sentence needs; the rest comes with the first sentence that needs it, or when the page is quiet, one thing after the other.
//   later(load)      load() runs about 4 s after the page is quiet: his files and the engine are here, no question is running, somebody looks at it. Without a page (a test) nothing runs by itself
//   everyday(text)   his tasks, lists, reminders, timers, sums, accounts and the clock: no team beside the usual way ever takes one of these, so nothing is fetched first. Strict: in doubt false
//   running(1 | -1)  a question begins, a question is answered: the quiet starts again
// Who uses it: extra/index.js (the teams), wit/door.js (small talk), renaissance/more.html (how an answer is drawn). Test: tests/test_p0101_later.mjs
const W = globalThis, D = W.document, L = [], wait = (ms) => new Promise((ok) => setTimeout(ok, ms)); let at = 0, on = false, open = 0;
const seen = () => (D.hidden ? new Promise((ok) => D.addEventListener('visibilitychange', ok, { once: true })) : 0);
/** a question runs or ran just now, or JARVIS's page is still waking its engine (20 s at most: with no signal it may never come) */
const born = Date.now(), busy = () => open > 0 || !!(W.JREADY && (W.JREADY.asking() || (!(W.JARVIS_SMART && W.JARVIS_SMART.plus) && Date.now() - born < 20000))) || Date.now() - at < 3500;
/** the page tells when a question begins (1) and when it is answered (-1) */
export const running = (n) => { open = Math.max(0, open + n); at = Date.now(); };
async function still(s) { for (let k = 0, n = 0; k < s && n < 90; n++) { await wait(1000); await seen(); k = busy() ? 0 : k + 1; } }
async function go() {
  await Promise.race([W.JREADY ? W.JREADY.ready : 0, wait(20000)]); await still(4);
  while (L.length) { await seen(); if (busy()) await still(2); try { await L.shift()(); } catch (e) { /* it comes with the sentence that needs it */ } await wait(40); }
  on = false;
}
export function later(load) { if (!D || !D.addEventListener) return; L.push(load); if (!on) { on = true; go(); } }

const HI = /^(?:(?:hey|hi|ok|okay|please|jarvis|so|and|now|can you|could you)\b[ ,]*)+/, MORE = /\b(?:every|each|daily|weekly|while|when|once|until|overnight|tonight|background|job|mac|pc|computer|laptop|windows|panel|page|button|counter|tile|widget|screen|dashboard|website|lead|client|call|text|message|picture|photo|countdown|chart|clock|tracker|calculator)s?\b|\band (?:tell|show|what|who|how|open|play|find|look)\b|^add (?:it|that|them)\b|[\n@]|https?:/;
const USUAL = [/^(?:add|new|make|create) (?:a |an |me a )?(?:task|reminder|note|event)\b/, /^add .{1,50} to (?:my |the )(?:[a-z-]+ ){0,2}list$/, /^(?:remember (?:that )?(?:my|the|i|he|she|we|[a-z]+ (?:is|likes|loves|owes|has))|note:|remind me (?:to|in|at|on|tomorrow))\b/, /^(?:set|start|stop|cancel) (?:a |an |the |my )?(?:\d+ (?:minute|second|hour) )?(?:timer|alarm)\b/,
  /^(?:(?:no|nah|actually|wait|sorry|oops) )*(?:make (?:it|that)|change (?:it|that) to) \d{1,3}(?:[: ]\d\d)?(?: ?(?:am|pm|minutes?|mins?|hours?|seconds?|secs?))?(?: instead)?$/, /^how (?:long|much time) is left(?: on (?:it|that|the timer))?$/,          // the timer he just set (act-thread.js); a team that made or runs something is awake anyway
  /^(?:(?:show|read|tell)(?: me)?|whats|what is|whats on|what is on|whats in) (?:on )?my (?:tasks?|to ?do(?: list)?|lists?|reminders|calendar|planner|day|(?:grocery|shopping|task) list)$/, /^what do i have (?:to do today|(?:to do |on )?(?:tomorrow|this week|next week|next))$/, /^(?:whats|what is) (?:the )?(?:time|date)$|^what (?:time|day) is it$/,
  /^(?:whats|what is|how much is) \$?[\d.,]+ ?(?:%|percent|plus|minus|times|x|divided|over|[-+*\/])[\d a-z.,$%*\/+-]*$/, /^(?:how are|hows|show|show me) my (?:accounts?|trades|trading)$|^(?:whats|what is|what was|what are) my (?:best|worst) day$|^(?:whats|what is|what are) my (?:rules|balance|win rate|accounts?|payouts?)$/];
export function everyday(text) { const t = String(text || '').toLowerCase().replace(/[\u2019'`]/g, '').replace(/[?!.]+\s*$/, '').replace(/[ \t]+/g, ' ').trim().replace(HI, ''); return t.length < 120 && !MORE.test(t) && USUAL.some((x) => x.test(t)); }
