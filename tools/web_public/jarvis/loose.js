// LOOSE WORDS (01-01): everyday wording that has a tool but never reached it. "I did 30 pushups", "make it 5" after a goal, "pause the timer", "yeah" to an offer he just made, "mute".
//   const L = createLoose()      L.hear(text, last) -> { to } the sentence the others understand | { run: [tool, args] } straight to the engine | { text, control, links } | null
//   last = { text, intent, pending } = the last answer on the screen      L.note(text, answer) after every answer
// Whole sentences only, and nothing here trades, sends or deletes. Test: tests/test_n0101_loose.mjs
import { capital, capitalOf } from './world/capitals.js?v=1';

const low = (s) => String(s == null ? '' : s).toLowerCase().replace(/[’']/g, '').replace(/[?!,;]+/g, ' ').replace(/\.(?=\s|$)/g, ' ').replace(/\s+/g, ' ').trim();
const core = (t) => t.replace(/^(?:(?:hey|ok|okay|so|and|well|please|jarvis|can you|could you|would you|oh|alright) )+/, '').replace(/(?: (?:please|for me|jarvis|sir|now|thanks))+$/, '');
// "twenty five" -> 25, up to ninety nine; "a hundred" -> 100
const ONE = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' '), TEN = 'twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
const digits = (t) => t.replace(/\b(?:a|one) hundred\b/g, '100').replace(new RegExp(`\\b(${TEN.join('|')})(?:[ -](${ONE.slice(0, 9).join('|')}))?\\b`, 'g'), (_, a, b) => String((TEN.indexOf(a) + 2) * 10 + (b ? ONE.indexOf(b) + 1 : 0))).replace(new RegExp(`\\b(${ONE.join('|')})\\b(?! (?:more|another|time))`, 'g'), (w) => String(ONE.indexOf(w) + 1));
const KIN = 'mom|mother|dad|father|sister|brother|wife|husband|girlfriend|boyfriend|son|daughter|boss|manager|friend|roommate|landlord|lawyer|accountant|dentist|doctor|barber|coach|neighbor|cousin|uncle|aunt|grandma|grandpa|teacher|nephew|niece|partner|coworker|trainer|mechanic|dog|cat';
const YES = /^(?:yes|yeah|yep|yup|ya|sure|ok|okay|please|yes please|do it|go ahead|go for it|sounds good|please do|ok do it|yeah do (?:it|that)|yes do (?:it|that)|sure do it|lets do it|that would be (?:great|nice|good))$/;
const DAY = '(?:today|yesterday|this morning|last night|(?:on |last |this )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)', NUM = '\\$?(\\d[\\d,]*(?:\\.\\d+)?)(?: ?(?:bucks|dollars|usd))?';
const TRADE = /\b(?:trad\w*|atlas|zlarior|rapid|nq|mnq|kalshi|bitcoin|payouts?|evals?|contracts?|bots?|stocks?|crypto|accounts?)\b/;
// what a body does is counted in its own unit; the same word for the same thing, so a week adds up
const UNIT = [[/^push ?ups?$/, 'push-ups'], [/^sit ?ups?$/, 'sit-ups'], [/^pull ?ups?$/, 'pull-ups'], [/^chin ?ups?$/, 'chin-ups'], [/^squats?$/, 'squats'], [/^burpees?$/, 'burpees'], [/^crunch(?:es)?$/, 'crunches'], [/^lunges?$/, 'lunges'], [/^dips?$/, 'dips'], [/^jumping jacks?$/, 'jumping jacks'], [/^(?:laps?)$/, 'laps'], [/^curls?$/, 'curls'], [/^reps?$/, 'reps']];
const unit = (w) => { const u = UNIT.find(([rx]) => rx.test(w)); return u ? u[1] : ''; }, BODY = 'push ?ups?|sit ?ups?|pull ?ups?|chin ?ups?|squats?|burpees?|crunch(?:es)?|lunges?|dips?|jumping jacks?|laps?|curls?|reps?';
const LISTS = 'packing|gift|gifts|wish|camping|christmas|birthday|party|travel|trip|beach|school|gym|movie|reading|bucket|hardware|costco|target|pharmacy|moving|cleaning';
// his offer, turned into the order: "Want me to remind you to be in bed by 11?" -> "remind me to be in bed by 11 pm"
export function order(said) {
  const m = /\b(?:Want me to|Do you want me to|Would you like me to|Shall I|Should I) ([^?\n]{4,90})\?\s*$/.exec(String(said || '')); if (!m) return '';
  const x = m[1].replace(/\byourself\b/g, 'myself').replace(/\byours?\b/g, (w) => (w === 'yours' ? 'mine' : 'my')).replace(/\byou\b/g, 'me').replace(/,? sir$/, '').trim();
  return /^(?:remind|add|set|read|show|open|find|write|make|draft|look up|look for|start|note|book|put|tell|explain|search|plan)\b/.test(x) ? x.replace(/^(remind me to be in bed by \d{1,2})$/, '$1 pm') : '';
}

export function createLoose(o = {}) {
  const now = o.now || Date.now; let paused = '', want = false, goal = null, kin = null, at = 0; const fresh = (x) => x && now() - x.at < 1200000;
  return {
    hear(text, last) {
      const raw = String(text == null ? '' : text).trim(), t = digits(core(low(raw))), L = last || {}; let m; if (!t || t.length > 140) return null;
      if (YES.test(low(raw)) && !L.pending && !L.offer && !/^(?:act_|w_ask|core_ask|k_ask)/.test(L.intent || '')) { const x = order(L.text); if (x) return { to: x }; }
      // a capital is a fact that fits on the phone: no website, no waiting, no "which one did you mean"
      if ((m = /^(?:(?:do you know |tell me )?(?:what|whats|what is|whats is|name) )?(?:the )?capital(?: city)? (?:of|for|in) (.{3,40})$|^(?:what is |whats )?(.{3,30}?)s capital(?: city)?$/.exec(t)) && !/\b(?:market|gains?|one|crime|world)\b/.test(t)) { const c = capital(m[1] || m[2]); if (c) { const x = c.note || `${c.city}, sir. The capital of ${/^(?:United|Philippines|Bahamas|Maldives|Gambia|Comoros|Seychelles|Marshall|Solomon|Czech Rep|Dominican Rep|Central|Democratic|Republic)/.test(c.place) ? 'the ' : ''}${c.place}.`; return { text: x, say: x, intent: 'world_fact', private: false }; } }
      if ((m = /^(?:what|which) (?:country|state|place) (?:is|has) (.{3,30}?) (?:the|as its|as the) capital(?: of| city of)?$|^(.{3,30}?) is the capital of (?:what|which)(?: country| state)?$/.exec(t))) { const c = capitalOf(m[1] || m[2]); if (c) return { text: `${c.place}, sir.`, say: `${c.place}, sir.`, intent: 'world_fact', private: false }; }
      // private words and the AI: off until he says so himself, and he can take it back. The page keeps the choice (localStorage 'jarvis.words2ai'); codes, passwords, card and phone numbers are cut out either way
      if ((L.intent === 'kept_private' && /^(?:yes )?(?:always send (?:it|them|that)|send it always|stop asking(?: me)?|dont ask(?: me)?(?: (?:again|every time))?)$/.test(t)) || /^(?:always )?(?:let|allow) (?:the |your )?(?:ai|ai brain|smart brain) (?:to )?(?:read|see|have|use) (?:everything|all|what) (?:i (?:say|type|write|tell you)|my (?:own )?words)$|^always send my (?:own |private )?words(?: to the ai)?$/.test(t)) return { text: 'Done, sir. From now on my AI brain may read what you say to me, also about your money and your people. Codes, passwords, card and phone numbers still stay here. Say "keep my words here" to undo it.', say: 'Done, sir. Say: keep my words here, to undo it.', intent: 'words_on', words: true };
      if (/^(?:keep (?:all )?my (?:own |private )?words (?:here|private|on (?:this|my) phone)|(?:stop|dont|never) send(?:ing)? my (?:own |private )?words(?: to the ai)?)$/.test(t)) return { text: 'Kept here again, sir. Private words leave only when you say "send it".', say: 'Kept here again, sir.', intent: 'words_off', words: false };
      // his voice, on this phone
      if (/^(?:mute|mute (?:yourself|your voice|it)|go silent|silent mode|no voice|voice off|sound off|text only|(?:turn|switch) (?:your |the )?(?:voice|sound) off|(?:turn|switch) off (?:your |the )?(?:voice|sound)|(?:stop|dont) (?:reading|read) (?:it |that |things |everything )?out loud|stop talking out loud)$/.test(t)) return { text: 'Muted, sir. I answer on the screen until you say "unmute".', say: '', control: 'mute', intent: 'control' };
      if (/^(?:unmute|unmute (?:yourself|your voice)|voice on|sound on|talk again|(?:start|keep) talking(?: again)?|you can (?:talk|speak)(?: again)?|speak again|(?:turn|switch) (?:your |the )?(?:voice|sound) (?:back )?on|(?:turn|switch) (?:back )?on (?:your |the )?(?:voice|sound)|use your voice|talk to me out loud)$/.test(t)) return { text: 'Voice on, sir.', say: 'Voice on, sir.', control: 'unmute', intent: 'control' };
      // a file he just found is read by the one who found it
      if (L.text && !/\?\s*(?:\n|$)|\.(?:txt|pdf|docx?|xlsx?|csv|md|rtf|pages|html?)\b/i.test(L.text) && /^(?:(?:read|say) (?:it|that|this)(?: (?:to me|out loud|aloud|again))+|read (?:it|that)|read it out)$/.test(t)) return { text: L.text, say: L.text, control: 'unmute', intent: 'w_again', private: L.private !== false };
      if (/^(?:change|switch|use)(?: to)? (?:your |a |the |another |a different |a new |different )*voice$|^(?:next|another|different|new) voice$|^i dont like (?:your|this) voice$/.test(t)) return { text: 'Pick it on the Voice page, sir: tap one and you hear it at once. Mine changes with it.', intent: 'control', links: [{ href: '../jarvis/voice.html', label: 'Voices' }] };
      // a timer that waits
      if (/^(?:pause|hold|freeze) (?:the |my )?(?:timer|countdown)$/.test(t)) { want = true; return { to: 'stop the timer' }; }
      if (paused && /^(?:resume|continue|unpause|restart|start|go on with|carry on)(?: (?:it|that|(?:the |my )?(?:timer|countdown)))?(?: again)?$/.test(t)) { const x = paused; paused = ''; return { to: `set a timer for ${x}` }; }
      // what his body did, and how much of it
      if ((m = new RegExp(`^(?:i )?(?:just )?(?:did|log|logged|finished|got in|done|add|knocked out) (?:(\\d{1,2}) sets of )?(\\d{1,4}) (${BODY})(?: today| just now| this morning)?$`).exec(t)) || (m = new RegExp(`^(?:(\\d{1,2}) sets of )?(\\d{1,4}) (${BODY})(?: done| today)?$`).exec(t))) return { run: ['done_log', { n: +m[2] * (+m[1] || 1), unit: unit(m[3]), verb: 'did' }] };
      if ((m = new RegExp(`^how many (${BODY})(?: (?:did|have) i (?:do|done|did|logged?|log))?(?: so far)?(?: (today|yesterday|this week|this month))?$`).exec(t))) return { run: ['done_count', { what: unit(m[1]), span: m[2] || 'today' }] };
      if ((m = /^how (?:much|many glasses of|many cups of|many bottles of) water(?: (?:did|have) i (?:drink|drank|had|have|drunk))?(?: so far)?(?: (today|yesterday|this week))?$/.exec(t)) && !/should/.test(t) && (m[1] || /\bi\b/.test(t))) return { run: ['done_count', { what: 'drink', span: m[1] || 'today' }] };
      if ((m = /^how (?:far|much|many miles)(?: did| have) i (run|ran|walk|walked|bike|biked|swim|read|sleep|slept)(?: so far)?(?: (today|yesterday|this week|this month|last night))?$/.exec(t))) return { run: ['done_count', { what: { ran: 'run', walked: 'walk', biked: 'bike', slept: 'sleep' }[m[1]] || m[1], span: m[2] === 'last night' ? 'today' : m[2] || 'this week' }] };
      // money that came in on the side; a bare "I made 60 today" stays with his trades
      if (!TRADE.test(t) && (m = new RegExp(`^i (?:just )?(?:made|earned|got|got paid|was paid|got tipped) ${NUM}(?: (${DAY}))? (?:for |doing |by |in (?=tips)|from (?=(?:the |my |a )?(?:\\w+ing|side|odd|gig|job|shift|tips|yard|garage)\\b))?((?!from |for |in |on |and |so |if |an? (?:hour|day|week)|per |each )(?:the |my |a )?[a-z]+ing(?: [a-z ]{2,40}?)?|(?:tips|(?:the |my |a )?(?:side job|odd job|gig|job|shift|yard sale|garage sale)(?: [a-z ]{2,30}?)?))(?: (${DAY}))?$`).exec(t)) || !TRADE.test(t) && (m = new RegExp(`^i (?:just )?(?:made|earned|got paid|was paid|got) ${NUM}(?: (${DAY}))? for ([a-z][a-z ]{2,40}?)(?: (${DAY}))?$`).exec(t)) && !/^(?:christmas|my birthday|free|a (?:week|month|day)|the (?:week|month|day))$/.test(m[3])) return { run: ['earned', { amount: m[1].replace(/,/g, ''), what: m[3], when: (m[2] || m[4] || '').replace(/^(?:on|last|this) (?=\w+day$)/, '') }] };
      if ((m = /^spent (\$?\d.*)$/i.exec(raw))) return { to: 'I spent ' + m[1] };
      // goals: the one on the table
      if ((m = /^(?:change|update|switch|move|raise|lower|set) (?:my |the |that )?goal to (.{1,120})$/i.exec(raw.replace(/[.!?]+$/, ''))) || (fresh(goal) && /^Your goal/.test(L.text || '') && (m = /^(?:(?:no|actually|wait|nah) )?(?:make|change|set) (?:it|that) (?:to )?(\d[\d,]*(?: [a-z ]{2,40})?)(?: instead)?$/.exec(t)))) return { run: ['goal_change', { to: m[1] }] };
      if (/^(?:drop|delete|remove|forget|cancel|scratch) (?:my |the |that |this )goal$/.test(t)) return { run: ['goal_drop', {}] };
      if ((m = /^(?:please )?(?:remember|save|note|keep)(?: that)? ([a-z]{2,14}['’]?s (?:cell |phone |work |home )?(?:number|phone|cell|email|address) is .{4,60})$/i.exec(raw.replace(/[.!]+$/, '')))) return { to: m[1] };
      // "my sister got a job" ... "what's her name": the one we talk about, never mine
      if ((m = new RegExp(`\\bmy (${KIN})\\b`).exec(t))) kin = { w: m[1], at: now() };
      if ((m = new RegExp(`^(?:what is |whats |what was |tell me )?my (${KIN})s name(?: again)?$`).exec(t))) return { to: `who is my ${m[1]}` };
      if (/^(?:what is |whats |what was |remind me )(?:her|his|their) name(?: again)?$/.test(t)) { const who = /^Noted: |^You never told me who/.test(L.text || '') || !fresh(kin) ? '' : kin.w, n = /^k_/.test(L.intent || ''); if (fresh(kin) && (who || n)) return { to: `who is my ${kin.w}` }; if (n) return { to: /\bhis\b/.test(t) ? 'who is he' : 'who is she' }; }
      // a season or a holiday he counts down to
      if ((m = /^(?:how (?:many (?:more )?days|long)(?: is it| are (?:there|left))?|days|countdown) (?:until|till|til|to|before) (?:the )?(spring|summer|fall|autumn|winter|christmas(?: eve)?|halloween|thanksgiving|new ?years?(?: day| eve)?|valentines(?: day)?|independence day|fourth of july|4th of july)$/.exec(t))) return { run: ['days_to', { day: /july/.test(m[1]) ? 'independence day' : m[1].replace(/^newyear/, 'new year') }] };
      // a list by its name
      if ((m = new RegExp(`^(?:add|put) (.{2,120}?) (?:to|on|in|onto) (?:the |my )?(${LISTS})$`, 'i').exec(raw.replace(/[.!?]+$/, '')))) return { to: `add ${m[1]} to my ${m[2].toLowerCase()} list` };
      if ((m = new RegExp(`^(?:whats|what is|show me|read me|read|show) (?:on )?my (${LISTS}) list$`).exec(t))) return { run: ['list_read', { list: m[1] }] };
      // every morning, tell me
      if ((m = /^every (day|morning|evening|night|weekday|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: at (\d{1,2}(?::\d\d)? ?(?:am|pm)?))? (?:tell|give|show|read|send|text) me (?:about )?(.{3,80})$/.exec(t)) || (m = /^(?:tell|give|show|read|send) me (?:about )?(.{3,80}?) every (day|morning|evening|night|weekday|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: at (\d{1,2}(?::\d\d)? ?(?:am|pm)?))?$/.exec(t)) && (m = [0, m[2], m[3], m[1]])) return { to: `remind me every ${m[1]} at ${m[2] || (/evening|night/.test(m[1]) ? '8 pm' : '8 am')} to check ${m[3]}` };
      if (/^act_ask/.test(L.intent || '') && /^(?:cancel|forget|scratch|drop|leave|skip)(?: it| that)?$/.test(t)) return { to: 'never mind' };
      return null;
    },
    /** after every answer; may give the answer back in better words */
    note(text, r) {
      const s = String((r && r.text) || ''), m = /^Stopped the .{0,40}timer\. It had (.+?) left/.exec(s); if (want && m) { paused = m[1]; r.text = r.say = `Paused, sir. ${m[1]} left. Say "resume" and it runs on.`; } else if (/^\S+ (?:minutes?|hours?|seconds?).{0,30}, started\b/.test(s)) paused = ''; want = false;
      if (/^Your goal(?: is now)?: /.test(s)) goal = { at: now() };
    },
    fresh() { paused = ''; want = false; goal = null; kin = null; },
  };
}
