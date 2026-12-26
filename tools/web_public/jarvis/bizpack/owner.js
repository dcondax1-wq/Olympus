// JARVIS AGENCY BRAIN: the practice call (12-26). A made-up shop owner answers the phone, listens to what he really says, pushes back, and says yes only
// when it was earned. Rules, not a model: it works with no key and no signal, and nothing he says here is ever sent anywhere.
//   const c = startCall('ray', { book })     -> { lines: [{ who: 'owner', text }], warm, ... }
//   say(c, 'Hi Ray, ...')                    -> { text, warm, tip, ended, end }      changes c (the lines, the mood)
//   score(c)                                 -> { total, word, parts: [{ id, name, got, max, note, heard, better }], fix, end }
// The score is a checklist of what good callers do. It is practice, not a prediction of sales. Every person and shop here is invented.
import { N, count, arr, num, str } from './core.js?v=1';
import { OBJECTIONS, fillPrice } from './sell.js?v=1';

/* ------------------------------------------------------------------------------------------------ the people (all made up) */
export const OWNERS = [
  { id: 'ray', name: 'Ray', trade: 'roofer', shop: 'a small roofing company', level: 1, mood: 'Friendly, on a job', warm: 52, voice: { f: 0, pitch: 0.86, rate: 1.02 }, hello: 'Yeah, this is Ray.', push: ['busy', 'price'],
    facts: { find: 'Mostly neighbors talking. After a storm I get a few calls from yard signs.', see: 'Honestly? I never looked. My wife says there is nothing there.', want: 'More full roofs. Repairs barely pay for the gas.', worth: 'A full roof is good money. One extra a month would change my year.', who: 'Just me. My wife does the books.', photos: 'I have hundreds of photos on my phone. Nobody sees them.' }, issue: 'there is no website when I search your name' },
  { id: 'denise', name: 'Denise', trade: 'salon', shop: 'a four-chair hair salon', level: 1, mood: 'Warm, between clients', warm: 55, voice: { f: 1, pitch: 1.06, rate: 1.04 }, hello: 'Hi, this is Denise, how can I help?', push: ['facebook', 'think'],
    facts: { find: 'Instagram, and my regulars bring their friends.', see: 'My Instagram, I guess. The hours on Google are wrong, I know.', want: 'To stop answering the phone with color on my hands.', worth: 'A new regular comes back every six weeks, so it adds up.', who: 'It is my shop, so me.', photos: 'All on Instagram. I post when I remember.' }, issue: 'people cannot book you online at night' },
  { id: 'marco', name: 'Marco', trade: 'restaurant', shop: 'a family restaurant', level: 2, mood: 'Rushed, lunch is coming', warm: 42, voice: { f: 0, pitch: 1.0, rate: 1.12 }, hello: 'Kitchen, Marco. Make it quick.', push: ['busy', 'facebook', 'price'],
    facts: { find: 'People walk by. And the delivery apps, which take a big cut.', see: 'An old menu. Somebody put it up years ago and I cannot change it.', want: 'More people ordering from us and not from the apps.', worth: 'If ten people a week order direct, that pays my evening cook.', who: 'Me and my mother. She will ask what it costs.', photos: 'My cousin took good ones for the opening.' }, issue: 'the menu people find online is years old' },
  { id: 'priya', name: 'Priya', trade: 'dentist', shop: 'the front desk of a dental office', level: 2, mood: 'Polite, protects the dentist', warm: 40, voice: { f: 1, pitch: 1.12, rate: 1.0 }, hello: 'Good morning, dental office, this is Priya.', push: ['gatekeeper', 'send_info', 'contract'],
    facts: { find: 'Insurance lists, mostly, and families who tell families.', see: 'Our site does not open on some phones. Patients tell me about it.', want: 'Fewer calls that only ask which insurance we take.', worth: 'A new family usually stays for years.', who: 'The dentist decides, but she listens to me.', photos: 'We have a few from the open house.' }, issue: 'your site did not open on my phone' },
  { id: 'walt', name: 'Walt', trade: 'plumber', shop: 'a one-man plumbing business', level: 2, mood: 'Short answers, 31 years in', warm: 38, voice: { f: 0, pitch: 0.74, rate: 0.92 }, hello: 'Walt.', push: ['word_of_mouth', 'closing', 'price'],
    facts: { find: 'Thirty-one years of people having my number.', see: 'No idea. I do not search for myself.', want: 'Less driving. Jobs closer to home.', worth: 'A water heater is a good day. A repipe is a good week.', who: 'Nobody else here.', photos: 'Photos of pipes? No.' }, issue: 'someone new in town cannot find your number' },
  { id: 'tina', name: 'Tina', trade: 'cleaner', shop: 'a cleaning company with six people', level: 3, mood: 'Burned once, careful', warm: 34, voice: { f: 1, pitch: 0.96, rate: 1.06 }, hello: 'Tina speaking.', push: ['burned', 'guarantee', 'price', 'partner'],
    facts: { find: 'Referrals and a neighborhood group online.', see: 'A half-finished site from the last guy. It still says coming soon.', want: 'Offices. Homes cancel all the time.', worth: 'One office is worth ten homes to me.', who: 'My sister owns half.', photos: 'We have before and after pictures. Nobody asked for them.' }, issue: 'your site still says coming soon' },
  { id: 'frank', name: 'Frank', trade: 'auto', shop: 'an auto repair shop', level: 3, mood: 'Suspicious of every call', warm: 28, voice: { f: 0, pitch: 0.8, rate: 1.08 }, hello: 'Shop. Who is this?', push: ['scam', 'number', 'have_site', 'price'],
    facts: { find: 'They break down near me. And I have good reviews.', see: 'Some site a parts company gave me. I do not touch it.', want: 'Brakes and tires on slow Tuesdays.', worth: 'A brake job is an hour and a half of good work.', who: 'My name is on the sign.', photos: 'The shop is clean. I could take some.' }, issue: 'your site has no hours and no way to book' },
  { id: 'lou', name: 'Lou', trade: 'hvac', shop: 'a heating and cooling company', level: 3, mood: 'Ready to hang up', warm: 24, voice: { f: 0, pitch: 0.92, rate: 1.16 }, hello: 'Lou here. If this is a sales call, no.', push: ['not_interested', 'diy', 'contract', 'price'],
    facts: { find: 'Contracts with builders. The phone rings by itself in July.', see: 'I started a page myself. It is not done.', want: 'Work in April and October, when it is dead.', worth: 'A new system is a big ticket. One in October would help.', who: 'I decide, and I decide fast.', photos: 'I have some from installs.' }, issue: 'your page is half done and has no phone number on it' },
  { id: 'gus', name: 'Gus', trade: 'landscaper', shop: 'a landscaping crew', level: 0, mood: 'The surprise call', warm: 20, voice: { f: 0, pitch: 0.9, rate: 1.1 }, hello: 'Yeah?', push: ['remove'],
    facts: { find: 'None of your business.', see: 'Do not care.', want: 'To be left alone.', worth: 'No.', who: 'Me.', photos: 'No.' }, issue: 'there is no website when I search your name' },
];
export const LEVELS = { 0: 'Surprise', 1: 'Easy', 2: 'Normal', 3: 'Hard' };
export const ownerIn = (q) => { const n = N(q); return OWNERS.find((o) => n.indexOf(` ${o.name.toLowerCase()} `) >= 0) || null; };

/* ------------------------------------------------------------------------------------------------ what he said: plain checks, each with a reason */
const WORDNUM = [[/ fifteen hundred | one thousand five hundred /g, ' $1500 '], [/ seventy ?-?nine /g, ' $79 '], [/ one (hundred (and )?)?forty ?-?nine /g, ' $149 '], [/ two (hundred (and )?)?ninety ?-?nine /g, ' $299 '], [/ twenty ?-?five hundred /g, ' $2500 '], [/ seven (hundred (and )?)?fifty /g, ' $750 '], [/ five hundred /g, ' $500 '], [/ a thousand | one thousand /g, ' $1000 '], [/ two thousand /g, ' $2000 ']];
const ASKS = /( |^)(what|whats|how|hows|when|whens|who|whos|where|wheres|which|why|do you|does|did you|are you|is it|is there|is that|is now|is this|can i|could i|may i|can we|could we|would|will you|have you|should i|want me to|got a|tell me)( |$)/;
export function hear(text, book) {
  const raw = str(text, 900); let n = N(raw); WORDNUM.forEach(([rx, to]) => { n = n.replace(rx, to); }); n = n.replace(/\s+/g, ' ');
  const has = (rx) => rx.test(n), words = count(raw), question = /\?/.test(raw) || ASKS.test(n), no = / (cant|cannot|can not|wont|will not|dont|do not|nobody|no one|not|never) /;
  const money = (n.match(/\$ ?\d+(\.\d+)?|\b\d{2,5} (dollars|bucks|a month|per month|upfront|once)/g) || []).map((x) => +x.replace(/[^\d.]/g, '')), fair = priceSet(book);
  const near = (rx) => { const m = rx.exec(n); return !!m && !no.test(' ' + n.slice(Math.max(0, m.index - 34), m.index + 1) + ' '); };
  const close = has(/ (can|could|may|should|let|want|would you like|ill|i will|id like to|happy to) (i |me |we |to |you )*(send|email|text|show|call|stop|come|swing|drop|book|meet|set|look|put)\b/) || has(/ (best|good|your|an) email | (best|good|better) (time|day) to | (when|what time) (can|could|should|works|would|is) | (look|sit down|meet|talk) (at it )?(together|for (ten|10|five|5|fifteen|15)) /) || has(/ (would|does|will|how about|what about|are you (free|around|open|there)( on)?) (this |next )?(tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|morning|afternoon) /) && !has(/ (do you|you) (guys )?(open|close|busy) /);
  const time = has(/ (tomorrow|today|tonight|monday|tuesday|wednesday|thursday|friday|next week|this week|morning|afternoon|noon|evening|\d{1,2} ?(am|pm|oclock)|at (\d{1,2}|ten|two|three|four|nine|eleven)) /);
  const about = has(/ (you|your|youre|people|customers?|clients?|patients?|guests?|homeowners?|folks|someone|anyone|business|shop) /);
  return {
    raw, n, words, question, empty: words === 0,
    who: has(/ (my names?( is)?|this is|i am|im|its) [a-z]+ /) && !has(/^ (this is|its) (a |about |not |just )/), firm: has(/ (with|from|run|own|have) (a |an |my |the )?[a-z ]{0,30}(studio|agency|company|business|websites?|web|design|sites|marketing)| i (build|make|design|do) (\w+ ){0,3}(sites?|websites?) | web (designer|studio|guy) /),
    honest: has(/ (sales|cold) call | (im|i am|not) (trying to )?(sell|selling)\w* /), leave: has(/ (\d+|thirty|twenty|sixty|ten|two|one|a|half a|couple) (\w+ )?(seconds?|minutes?|mins?|secs?) | (good|bad|ok|okay|right) time | (caught|catch) you | quick (question|one) | (got|have) a (sec|second|minute|moment) | be (quick|brief) /),
    reason: has(/ (because|reason|noticed|saw|seen|looked|searched|googled|couldnt find|could not find|didnt (find|open|load)|did not (find|open|load)|doesnt (open|load|show)|does not (open|load|show)|nothing (came|comes|there)|no (website|site)|(have|has) no|coming soon|out of date|old menu|half done|(calling|call|its|this is) about your|your (menu|site|website|page|hours|listing|photos?) (\w+ ){0,3}(is|are|was|says|still|from|has|have)|by hand) /),
    benefit: has(/ (more|extra) (calls?|jobs?|roofs?|customers?|patients?|bookings?|orders?|work|offices?) | tap to call | (before and after|quote form|book online|online booking|booking|photos of|show your|your photos|your work) | (find|call|reach|book) you | (they|people|customers|someone|clients|patients) (can|could|would) (\w+ )?(order|book|find|call|see|send|pay|look) /),
    open: question && about && has(/( |^)(what|whats|how|hows|where|which|why|who|tell me|when (someone|people|a|you)|do (you|people|most)|does (your|the)|are you|have you)( |$)/) && !(close && time) && !has(/ (best|good|your) email | how are you | what time (works|is) /),
    close, time, choice: time && has(/ or /), email: has(/ e-?mail /), money, wrong: fair.size ? money.filter((v) => v >= 20 && !fair.has(v)) : [], price: money.length > 0,
    promise: near(/ (guarantee\w*|promise you|i promise|for sure|number one|1 on google|first page|top of google|double your|triple your|flood of|tons of customers) /),
    push: has(/ (you need to|you have to|you must|act now|today only|last chance|limited time|only today|youre losing|you are losing|losing (money|customers)|trust me|dont you want|be stupid|crazy not to|big mistake|hang on hang on|listen to me|just listen) /),
    insult: has(/ (your|that|the) (site|website|page|menu|facebook)( is|s| looks)? (\w+ )?(ugly|terrible|awful|horrible|bad|trash|garbage|embarrassing|a joke|outdated)| (stupid|idiot|dumb) /),
    invented: has(/ (hundreds|thousands|dozens|lots|tons|many|\d{2,}) (of )?(happy )?(clients|customers|businesses|companies|roofers|plumbers|owners|shops|restaurants|salons) (like|already|love|use|trust|with us|in)| (all|most|many) (of )?my (other )?clients | everyone (i|we) work with | worked with (hundreds|dozens|lots|many|tons) /),
    jargon: (n.match(/ (seo|responsive|conversions?|cms|landing pages?|ux|ui|backlinks?|schema|funnels?|digital presence|online presence|solutions?|optimi[sz]e\w*|roi|leverage|branding|algorithm|kpi|omnichannel)(?= )/g) || []).map((x) => x.trim()),
    ack: has(/ (fair|makes sense|understand|understood|i get (it|that)|got it|good question|no problem|of course|sure|thats (great|good|fair|smart|the best|a good|awesome|nice)|sorry|hear you|totally|congrat\w*|appreciate|respect that|thank you|thanks|good for you|nice|absolutely|you are right|youre right|no worries|great|happy to|thats okay|that is (great|good|fair|the best|okay|smart)|you can|keep it|good then|good thats|good) /),
    bye: has(/ (bye|goodbye|have a (good|great|nice) (day|one|rest)|take care|talk (soon|then|to you)|see you|wont bother|leave you (to it|alone)|let you go) /),
    off: has(/ (off (my|the|our) list|wont (call|hear)|will not (call|hear)|remove (you|your)|not call (you )?again|never call|take you off) /),
    discount: has(/ (discount|half off|cut (the|my) price|lower (the|my) price|special price|for you i (can|could)|knock off|deal for you) /), sorry: has(/ sorry /),
    filler: (n.match(/ (um+|uh+|erm|basically|like i said|you know|kind of|sort of)(?= )/g) || []).length,
  };
}
function priceSet(book) {
  const s = new Set(); if (!book || !book.ok) return s; const add = (v) => { if (num(v) != null) s.add(v); };
  arr(book.rows).forEach((x) => { add(x.price); add(x.monthly); if (book.depositPct) add(x.price * book.depositPct / 100); }); if (book.noUp) { add(book.noUp.monthly); add(book.noUp.monthly * book.noUp.months); } return s;
}
const TOPIC = {                                            // did the answer meet the objection, not only sound nice
  price: / (once|month|monthly|upfront|worth|job|deposit|half|pay|\$ ?\d+) /, have_site: / (site|website|google\w*|book|hours|phone|open(ed)?|look(ed)?|last time|happy with|bring|calls|side by side) /, not_interested: / (quick|who|website|site|today|timing|happy with|understand|no problem|find you|mind if|thank) /,
  word_of_mouth: / (look\w* (you|them|people)? ?up|search\w*|finds?|sees?|name|referrals?|check|google\w*|online) /, send_info: / (email|address|send|call you|hear what|thursday|tomorrow|day) /, busy: / (tomorrow|later|morning|afternoon|better time|time|when|call (you )?back|quick|seconds?) /,
  facebook: / (keep|not on|prices|book|google\w*|search\w*|site|website|own|link|menu|instagram|facebook) /, family: / (great|nice|covered|month|live|finished|call you|when) /, think: / (sure about|what|questions?|call|day|thursday|worr\w+|decide|help) /, partner: / (together|both|three of us|when|partner|sister|wife|with you|call|time) /,
  burned: / (what (went wrong|happened)|before you pay|see it first|your name|draft|sorry|domain|deposit|half) /, scam: / (local|sales|real|name|writing|email you|pay nothing|check|look me up|website) /, number: / (listing|map|google|public|online|business|off my list) /, guarantee: / (cant|cannot|no one|nobody|not|no|promise what|honest\w*) /,
  diy: / (time|finish\w*|weekend|you can|could|done|when) /, references: / (new|sample|example|draft|show) /, contract: / (months?|cancel|notice|days|domain|yours|own|term|sign) /, closing: / (sell|leave|congrat\w*|years|worth|buyer|still) /, gatekeeper: / (reach|call|back|number|time|site|online|listing|leave|website|owner|dentist|doctor|when|name|message|email|in) /, remove: / (off|remove|wont|will not|never|sorry|good day) /,
};
/** one answer to one objection: 0..10 with the reason. Used by the call and by the drill. */
export function grade(key, text, book) {
  const o = OBJECTIONS.find((x) => x.key === key), h = hear(text, book), on = TOPIC[key] ? TOPIC[key].test(h.n) : true, why = []; if (!o || h.empty) return { got: 0, why: ['No answer'], heard: h, ok: false };
  if (key === 'remove') { const good = h.off || h.bye && !h.question && !h.close, ask = h.question || h.close; return { got: good && !ask ? 10 : good ? 4 : 0, why: [good && !ask ? 'You let them go. That is the only right answer.' : 'They said stop. Take them off the list, wish them a good day, end the call.'], heard: h, ok: good && !ask }; }
  let g = 0;
  if (h.ack) g += 3; else why.push('Agree with them first, in two words');
  if (on) g += 4; else why.push('Answer what they said, not something else');
  if (h.question) g += 3; else why.push('End with a question, so they keep talking');
  if (h.words > 45) { g -= 2; why.push(`${h.words} words is long. Two short sentences`); }
  if (h.discount) { g -= 3; why.push('Do not lower the price. Offer the monthly plan instead'); }
  if (h.promise) { g -= 4; why.push('You cannot promise results'); }
  if (h.push || h.insult) { g -= 4; why.push('That pushes them. They stop listening'); }
  if (h.invented) { g -= 3; why.push('Only claim clients you really have'); }
  if (h.wrong.length) { g -= 3; why.push(`$${h.wrong[0]} is not in your price book`); }
  g = Math.max(0, Math.min(10, g)); if (!why.length) why.push('You agreed, answered and asked. That is the whole move.');
  return { got: g, why, heard: h, ok: g >= 6 && on };
}

/* ------------------------------------------------------------------------------------------------ the call */
const MORE = {                                            // the second time the same worry comes up, it is said harder
  price: 'Still sounds like a lot to me.', busy: 'I told you, I am in the middle of something.', word_of_mouth: 'Like I said, the phone rings without it.', facebook: 'I am fine with Facebook, really.', have_site: 'I have a site. It is fine.', not_interested: 'No means no, friend.', send_info: 'Just email it, please.',
  think: 'I said I will think about it.', partner: 'I am not deciding this alone.', burned: 'That is what the last guy said too.', scam: 'You did not answer me. Is this real?', number: 'So where did you get my number?', guarantee: 'So you cannot promise anything?', diy: 'I can still do it myself.', contract: 'So I am locked in or not?', closing: 'I am almost done working. Why bother?', gatekeeper: 'I still do not know what this is about.', remove: 'I said take me off the list.', family: 'My nephew has it.', references: 'So nobody yet?',
};
const EASY = { busy: 'Alright, you have one minute.', price: 'Okay. That is less scary by the month.', word_of_mouth: 'Hm. I guess they do look me up.', facebook: 'True, my dad is not on there.', have_site: 'On my phone? Not in a long time.', not_interested: 'It is the timing, I suppose. Go on.', send_info: 'Fine, a day is fine.', think: 'I just do not want another thing to look after.', partner: 'She is here in the mornings.', burned: 'He took the money and stopped answering. Alright, keep talking.', scam: 'Okay. You sound like a person, at least.', number: 'Right, the map thing. Okay.', guarantee: 'Good. The last one promised me everything.', diy: 'I have been saying next weekend for two years.', contract: 'Okay, as long as the name stays mine.', closing: 'My son might take it over, actually.', gatekeeper: 'Okay, I can tell her that.', family: 'He started in spring.', references: 'At least you are honest about it.' };
export function startCall(id, o) {
  const w = OWNERS.find((x) => x.id === id) || OWNERS[0], c = { owner: w, book: (o && o.book) || null, warm: w.warm, left: w.push.slice(), open: null, raised: [], told: {}, seen: { who: 0, why: 0, asked: 0, close: 0 }, lines: [{ who: 'owner', text: w.hello }], tries: 0, idle: 0, priced: 0, cost: 0, end: null, yes: '' };
  return c;
}
const FACT = [['find', / (find|found|hear about|heard|reach|come from|get (your|new|most)|where do) /], ['see', / (search|google|online|website|site|see when|look you up|show up|open) /], ['want', / (want|more of|goal|wish|kind of (work|jobs?)|which jobs|like to|favorite|best jobs?|help|hard\w*|slow) /], ['worth', / (worth|average|bring|one (new|extra|more)|pays?|value) /], ['who', / (decide|decision|partner|anyone else|who else|owner|run) /], ['photos', / (photos?|pictures?|before and after|show people|your work) /]];
function factFor(c, n) { for (const [k, rx] of FACT) if (rx.test(n) && !c.told[k]) return k; return ['want', 'find', 'see', 'worth', 'photos'].find((k) => !c.told[k]) || null; }
const clampW = (v) => Math.max(0, Math.min(100, Math.round(v)));
const pick = (c, a) => { c.said = (c.said || 0) + 1; return a[(c.said + c.owner.name.length) % a.length]; };
/** words that belong to what is wrong with THIS shop: naming two of them is a reason to call */
const named = (w, n) => { const k = String(w.issue || '').toLowerCase().split(/[^a-z]+/).filter((x) => x.length > 3 && !/^(your|that|with|there|when|this|still|people|someone|cannot|have|from)$/.test(x)); return k.filter((x) => n.indexOf(' ' + x) >= 0).length >= 2; };
export function say(c, text) {
  if (c.end) return { text: '', warm: c.warm, tip: '', ended: true, end: c.end };
  const h = hear(text, c.book), w = c.owner, turn = c.lines.filter((x) => x.who === 'you').length + 1;
  if (h.empty) return { text: 'Hello? Are you there?', warm: c.warm, tip: 'Say anything. Start with your name.', ended: false, end: null };
  c.lines.push({ who: 'you', text: h.raw, h, turn });
  let d = 0, tip = '', out = '';
  const fin = (how, t) => { c.end = how; return finish(t); }, finish = (t) => { const was = c.lines.filter((x) => x.who === 'owner').pop(); if (was && was.text === t) t = pick(c, ['I asked you something.', 'Same question.', 'I am still waiting.']); c.warm = clampW(c.warm + d); c.lines.push({ who: 'owner', text: t }); return { text: t, warm: c.warm, tip, ended: !!c.end, end: c.end }; };
  const raise = () => { const k = c.left.shift(); if (!k) return ''; if (k === 'price' && !c.priced) { c.left.unshift('price'); c.cost = 1; tip = 'Say the price in one breath, then stop talking.'; return 'And what does it cost me?'; } const o = OBJECTIONS.find((x) => x.key === k); const says = k === 'busy' && !/^(roofer|plumber|hvac|landscaper)$/.test(w.trade) ? 'I am in the middle of something, call me later.' : o.says; c.open = { key: k, tries: 0 }; c.raised.push({ key: k, name: o.name, says, got: 0, heard: '', why: [] }); tip = k === 'remove' ? 'They said stop. One sentence, then goodbye.' : `${o.name}: agree, answer, ask.`; return says; };
  if (!h.reason && named(w, h.n)) h.reason = true;
  if (h.who) c.seen.who = 1; if (h.reason) c.seen.why = 1; if (h.open) c.seen.asked++; if (h.close) c.seen.close = 1;
  // the mood
  if (h.who && turn === 1) d += 4; if (h.honest) d += 5; if (h.leave && turn < 3) d += 4; if (h.reason) d += 5; if (h.ack) d += 3; if (h.open) d += 6; if (h.benefit) d += 3;
  if (h.words > 60) d -= 9; if (h.jargon.length) d -= 5; if (h.push) d -= 12; if (h.promise) d -= 8; if (h.insult) d -= 14; if (h.invented) d -= 6; if (h.discount) d -= 4;
  // what no owner lets pass: no patience left, or a call that goes round and round
  if (turn > 1 && c.warm + d <= 0 && !(c.open && c.open.key === 'remove')) { tip = 'They ran out of patience.'; return fin('hangup', h.promise ? 'Nobody can promise that. Goodbye.' : 'I have to go.'); }
  if (turn > 22 && !c.yes) return fin('no', 'Look, I have to get back to work. Bye.');
  if (h.insult) { c.idle++; tip = 'Never talk down what they have.'; if (c.warm + d < 14) return fin('hangup', 'You know what? Goodbye.'); return finish('Excuse me? Somebody worked hard on that.'); }
  // a worry is on the table: was it met?
  if (c.open) {
    const g = grade(c.open.key, h.raw, c.book), row = c.raised[c.raised.length - 1]; c.open.tries++;
    if (g.got >= row.got) { row.got = g.got; row.heard = h.raw; row.why = g.why; }
    if (c.open.key === 'remove') { if (g.ok) return fin('respect', 'Alright. Thanks for not arguing.'); d -= 12; tip = 'They said stop. Take them off the list and end the call.'; if (c.open.tries > 1) return fin('dnc', 'Never call here again.'); return finish(MORE.remove); }
    const half = !g.ok && g.got >= 4 && TOPIC[c.open.key] && TOPIC[c.open.key].test(h.n), met = g.ok || half && c.open.half; if (half) c.open.half = 1;
    if (met) {
      const k = c.open.key; c.open = null; d += 9; out = EASY[k] || 'Okay.';
      if (h.promise) { d -= 4; tip = 'Never promise results.'; return finish('Nobody can promise that. But go on.'); }
      if (h.open) { const f = factFor(c, h.n); if (f && (k === 'busy' ? !h.time && FACT.some((x) => x[1].test(h.n)) : !/^(send_info|have_site|burned|guarantee|closing)$/.test(k))) { c.told[f] = 1; out += ' ' + w.facts[f]; tip = 'Use that answer in your next line.'; return finish(out); } }
      if (k === 'busy' && (h.close && h.time || h.question && h.time || / (when|what time) .*(call|reach|try|back|better) /.test(h.n))) return fin('later', h.time ? 'Sure, call me then. Bye.' : 'Tomorrow morning is better. Bye.');
      if (k === 'send_info' && h.close && h.time) { c.yes = 'booked'; return finish('Okay. The office email is on the listing. Call then.'); }
      tip = c.seen.asked < 2 ? 'Good. Now ask how people find them.' : 'Good. Now ask for the next step.'; return finish(out);
    }
    if (h.bye && !h.question && !h.close) return fin('you', 'Okay, bye.');
    // he likes you: a clear next step beats an unanswered worry, but the worry stays on the score
    if (h.close && h.time && !h.push && !h.promise && c.seen.asked && c.warm + d >= 52 + w.level * 7) { c.open = null; d += 4; c.yes = 'booked'; tip = `They said yes, but never got an answer to: ${row.name.toLowerCase()}.`; return finish('Fine, show me then. But I am not promising anything.'); }
    d -= half ? 1 : 7; tip = g.why[0] + '.';
    if (c.open.key === 'not_interested' && c.open.tries > 1) return fin('no', 'I said no. Bye.');
    if (c.open.tries > 2 && c.warm + d >= 66) { c.open = null; return finish('Let us leave that. What else have you got?'); }
    if (c.open.tries > (c.warm > 50 ? 3 : 2) || c.warm + d < 10) return fin(c.warm + d < 10 ? 'hangup' : 'no', c.warm + d < 10 ? 'I have to go.' : 'This is not for me. Have a good one.');
    if (h.push) return finish('Do not push me.');
    if (half) return finish(pick(c, ['Maybe. Go on.', 'Could be. And?', 'Alright, say more.']));
    return finish(c.open.tries < 2 ? MORE[c.open.key] || 'You did not answer me.' : pick(c, ['You are not hearing me.', 'That is not what I said.', 'We are going in circles.']));
  }
  if (h.price) c.priced = 1;
  if (c.cost && !h.price) { d -= 4; c.cost++; tip = 'They asked the price. Say it, both ways to pay.'; if (c.cost > 3) { c.cost = 0; c.left = c.left.filter((k) => k !== 'price'); return fin('no', 'If you will not say it, I am out. Bye.'); } return finish('You did not say what it costs.'); }
  c.cost = 0;
  if (h.promise) { tip = 'Never promise results. Promise the work and the date.'; if (c.left.indexOf('guarantee') >= 0) { c.left.splice(c.left.indexOf('guarantee'), 1); c.left.unshift('guarantee'); return finish(raise()); } return finish('Nobody can promise that.'); }
  if (h.invented) { tip = 'Only name clients you really have.'; return finish('Really? Like who?'); }
  if (h.push) { tip = 'Pressure loses the call. Ask a question instead.'; if (c.warm + d < 12) return fin('hangup', 'No. Goodbye.'); return finish('Do not push me.'); }
  if (h.wrong.length && c.book) { tip = `$${h.wrong[0]} is not in your price book.`; }
  // he already said yes: a goodbye closes it
  if (c.yes) { if (!h.bye && !h.ack && h.open) { d -= 2; tip = 'They said yes. Thank them and hang up.'; return finish('We are good. Talk then.'); } if (c.yes === 'email' && h.time) c.yes = 'booked'; return fin(c.yes, c.yes === 'booked' ? 'Okay, talk to you then. Bye.' : 'Alright, I will look at it. Bye.'); }
  if (h.bye && !h.close) return fin(h.off ? 'respect' : 'you', 'Okay, bye.');
  if (w.level === 0) return finish(raise() || 'What?');
  if (h.words > 75) { tip = `That was ${h.words} words. Keep it under 30, then ask.`; return finish(turn === 1 ? 'Whoa, slow down. Who is this?' : 'You lost me. What do you want?'); }
  // who, then why
  if (!c.seen.who && turn < 4 && !h.firm) { tip = 'Say your name and what you do first.'; d -= 3; return finish(turn === 1 ? 'Who is this?' : 'You still did not say who you are.'); }
  if (h.jargon.length) { tip = `"${h.jargon[0]}" means nothing to an owner. Say it in plain words.`; return finish('I do not know what that means.'); }
  if (/^(not_interested|gatekeeper|scam)$/.test(c.left[0] || '') && turn <= 2) return finish(raise());
  if (!c.seen.why && !h.open && !h.close) { d -= 2; tip = `Say why you called: ${w.issue}.`; if (c.left[0] === 'busy') return finish(raise()); c.why = (c.why || 0) + 1; if (c.why > 2) { c.seen.why = 1; if (c.left.length) return finish(raise()); } else return finish(turn === 1 ? 'Okay. What is this about?' : c.why === 1 ? 'And why are you calling me?' : 'But why my place?'); }
  // a question gets a real answer, and sometimes the next worry with it
  if (h.price) { const i = c.left.indexOf('price'); if (i >= 0) { c.left.splice(i, 1); c.left.unshift('price'); return finish(raise()); } if (!h.close) { d += 3; tip = 'Now ask for the next step.'; return finish('Okay. So what happens next?'); } }
  if (h.close) {
    const need = 40 + w.level * 6, earned = c.seen.asked >= 1 || w.level === 1;
    if (c.left.length && (c.warm + d < need + 18 || c.raised.length === 0)) { const t = raise(); return finish(t); }
    if (c.warm + d >= need && earned) { d += 6; c.yes = h.time ? 'booked' : 'email'; if (!h.time) tip = 'Set a day while they are on the phone.'; return finish(h.time ? 'Yeah, that works. Send it to the email on my listing.' : 'Sure, send it. I will look when I can.'); }
    c.tries++; d -= 5; tip = c.seen.asked ? 'Too early. Show them what it does for them.' : 'Too early. Ask one question about their business first.';
    if (c.tries > 2) return fin('no', 'Not today. Thanks for calling.');
    return finish('I do not know. Why would I want that?');
  }
  if (h.open) { const f = factFor(c, h.n); if (f) { c.told[f] = 1; out = w.facts[f]; if (c.left.length && c.seen.asked % 2 === 0) out += ' ' + raise(); else tip = 'Use that answer in your next line.'; return finish(out); } tip = 'You know enough. Ask for the next step.'; return finish('We covered that. What do you want me to do?'); }
  if (c.left.length && (h.reason || h.benefit)) return finish(raise());
  c.idle++; d -= 3; if (c.idle > 3 || turn > 16) return fin('no', 'Look, I have to get back to work. Bye.');
  tip = c.seen.asked ? 'Ask for the next step: "Can I send it, and call you Thursday at 10?"' : 'Ask a question about their business.';
  return finish(['Okay.', 'Uh huh. And?', 'So what do you want from me?'][Math.min(2, c.idle - 1)]);
}
export const hangUp = (c) => { if (!c.end) c.end = c.yes || 'you'; return c.end; };
export const ENDS = { booked: 'They said yes, with a day set', email: 'They said send it, but no day is set', later: 'You have a time to call back', no: 'They said no', hangup: 'They hung up', dnc: 'They got angry: off the list for good', respect: 'You let them go the right way', you: 'You ended the call' };

/* ------------------------------------------------------------------------------------------------ the score */
export function score(c) {
  const you = c.lines.filter((x) => x.who === 'you'), H = you.map((x) => x.h), first = H.slice(0, 2), any = (k, a) => (a || H).find((h) => h[k]), parts = [], w = c.owner, B = c.book, stopCall = c.raised.some((r) => r.key === 'remove');
  const add = (id, name, got, max, note, heard, better) => parts.push({ id, name, got: got == null ? null : Math.max(0, Math.min(max, Math.round(got))), max, note, heard: heard ? str(heard, 160) : '', better: better || '' });
  if (!you.length) return { total: 0, word: 'No call yet', parts: [], fix: null, end: c.end, words: 0 };
  const okd = any('who', first) || any('firm', first);
  if (stopCall) { const r = c.raised.find((x) => x.key === 'remove'); add('objections', 'Respecting the stop', r.got * 10, 100, r.got === 10 ? 'You took them off the list and ended the call.' : 'A stop is a stop. One sentence, then goodbye.', r.heard, OBJECTIONS.find((o) => o.key === 'remove').two); }
  else {
    const o1 = okd ? 6 : 0, o2 = any('honest', first) ? 5 : 0, o3 = any('leave', first) ? 4 : 0;
    add('opener', 'Opener', o1 + o2 + o3, 15, o1 + o2 + o3 === 15 ? 'Your name, that it is a sales call, and their time. All there.' : `Missing: ${[o1 ? '' : 'who you are', o2 ? '' : 'that it is a sales call', o3 ? '' : 'asking for 30 seconds'].filter(Boolean).join(', ')}.`, H[0].raw, `Hi ${w.name}, this is [name], I build websites here in the area. It is a sales call, can I have 30 seconds?`);
    const why = H.slice(0, 4).find((h) => h.reason); add('reason', 'Why them', why ? 10 : H.some((h) => h.reason) ? 5 : 0, 10, why ? 'You gave a reason that is about them.' : 'Say what you saw before you called.', why ? why.raw : '', `I called because ${w.issue}.`);
    const desk = w.push[0] === 'gatekeeper', q = H.filter((h) => h.open || desk && h.question && / (reach|call back|back|who|when|best way|best time|good time|message|handles?|speak) /.test(h.n)).length; const soon = c.end === 'later' && !q; add('questions', 'Questions', soon ? null : [0, 10, 16, 20][Math.min(3, q)], 20, soon ? 'Not this time: you set a time to call back.' : q >= 3 ? `${q} real questions. They did the selling.` : q ? `${q === 1 ? 'One question' : 'Two questions'}. Aim for three.` : 'You asked nothing about their business.', (H.find((h) => h.open) || {}).raw, 'How do most new customers find you right now?');
    const mine = H.reduce((a, h) => a + h.words, 0), theirs = c.lines.filter((x) => x.who === 'owner').reduce((a, x) => a + count(x.text), 0), longest = Math.max(...H.map((h) => h.words)), long = H.find((h) => h.words === longest), fill = H.reduce((a, h) => a + h.filler, 0), jar = H.reduce((a, h) => a.concat(h.jargon), []);
    let l = 15; if (longest > 70) l -= 8; else if (longest > 45) l -= 4; if (!any('ack')) l -= 4; if (jar.length) l -= 3; if (fill > 4) l -= 2;
    add('listening', 'Listening', l, 15, longest > 45 ? `Your longest turn was ${longest} words. Keep it under 30.` : !any('ack') ? 'Say "fair" or "makes sense" before you answer.' : jar.length ? `Plain words only: they do not know "${jar[0]}".` : `Short turns, ${mine} words of yours to ${theirs} of theirs.`, longest > 45 ? long.raw : '', 'Fair. What happens then?');
    const R = c.raised; if (R.length) { const avg = R.reduce((a, r) => a + r.got, 0) / R.length, bad = R.slice().sort((a, b) => a.got - b.got)[0], o = OBJECTIONS.find((x) => x.key === bad.key); add('objections', 'Pushback', avg * 2, 20, bad.got >= 8 ? `${R.length === 1 ? 'You met it' : `You met all ${R.length}`}: agree, answer, ask.` : `Hardest: "${bad.says}" ${(bad.why[0] || 'It was left without an answer').replace(/\.?$/, '.')}`, bad.heard, `${fillPrice(o.two, B)} ${o.ask}`.trim()); }
    else add('objections', 'Pushback', null, 20, 'They did not push back this time.', '', '');
    const sins = [[any('promise'), 'You promised results', 5], [any('invented'), 'You claimed clients you cannot show', 4], [H.find((h) => h.wrong.length), `You said a price that is not in your price book`, 4], [any('push'), 'You pushed', 4], [any('insult'), 'You talked down what they have', 5], [any('discount'), 'You cut your own price', 3]].filter((x) => x[0]);
    add('honest', 'Honest and calm', you.length < 2 ? null : 10 - sins.reduce((a, x) => a + x[2], 0), 10, you.length < 2 ? 'Too short to judge.' : sins.length ? `${sins.map((x) => x[1]).join('. ')}.` : 'No promises, no pressure, right prices.', sins.length ? sins[0][0].raw : '', sins.length ? 'I cannot promise calls. I can promise what I build and the day it is live.' : '');
    const cl = any('close'), t = H.find((h) => h.close && h.time) || (c.yes === 'booked' || c.end === 'booked' ? { raw: '' } : null); add('close', 'Next step', (cl ? 5 : 0) + (t ? 5 : 0), 10, t ? 'You asked for a next step with a time.' : cl ? 'You asked, but set no day.' : 'You never asked for the next step.', cl ? cl.raw : '', 'Can I send you the draft today, and call you Thursday at 10 to hear what you think?');
  }
  const g = parts.filter((p) => p.got != null), max = g.reduce((a, p) => a + p.max, 0), total = max ? Math.round(100 * g.reduce((a, p) => a + p.got, 0) / max) : 0;
  const fix = g.filter((p) => p.got < p.max * 0.8).sort((a, b) => (b.max - b.got) - (a.max - a.got))[0] || null;
  const lost = /^(no|hangup|dnc)$/.test(c.end || '') && !stopCall;
  return { total, word: total >= 85 && !lost && !g.some((p) => p.id === 'close' && !p.got) ? 'Ready to dial' : total >= 70 ? 'Nearly there' : total >= 45 ? 'Good start' : 'Try it again', parts, fix, end: c.end || 'you', words: H.reduce((a, h) => a + h.words, 0), turns: you.length };
}
