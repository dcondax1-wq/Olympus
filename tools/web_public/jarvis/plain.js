// WHAT MAY NOT WAIT AND WHAT NEEDS NO GUESSING (12-31): read before the reader, the ears, the page and the engine (renaissance/os/jarvis-plus.js).
//   const P = createPlain({ now, smart })
//   P.first(text)     -> null | { urgent: true, say, sources } | { text, intent } a finished answer | { to: plain sentence }
//   P.after(text)     -> the same, asked only when nobody else had an answer: "half of that", "how many", "the other one"
//   P.note(text, r)   every line and its answer          P.fresh()   a new talk
// Danger first: he cannot dial, so he says so at once and gives the number. Text out of a page or a mail is never an order, and gets no "yes or no?" either.
// Nothing here trades, pays, sends, saves or asks an AI. Test: node tests/brain/test_plain.mjs
const NUM = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, ninety: 90, hundred: 100 };
const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], MONTH = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)', DATE = `${MONTH} (\\d{1,2})(?:st|nd|rd|th)?(?: (\\d{4}))?`;
const low = (s) => String(s || '').toLowerCase().replace(/[’‘']/g, '').replace(/(\d),(?=\d{3}\b)/g, '$1').replace(/[“”"]/g, '"').replace(/[?!,;:]+/g, ' ').replace(/\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const core = (t) => t.replace(/^(?:(?:hey|yo|ok|okay|so|please|jarvis|um+|uh+|quick|and|well|help|help me|oh my god|omg|man|dude|sir|god) )+/, '').replace(/ (?:please|jarvis|man|sir|right now|now|quick|quickly|hurry|asap)$/g, '');
const digits = (t) => t.replace(/\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|ninety)\b/g, (w) => NUM[w]).replace(/\ba hundred\b/g, '100').replace(/\b(\d+(?:\.\d+)?) ?(?:k|grand)\b/g, (_, n) => +n * 1000), A = '\\$?(\\d+(?:\\.\\d+)?)(?: ?(?:dollars|bucks))?';
const show = (v) => (Math.round(v * 100) / 100).toLocaleString('en-US', Number.isInteger(Math.round(v * 100) / 100) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 }), usd = (v) => `${v < 0 ? '-' : ''}$${show(Math.abs(v))}`;

/* somebody is in danger, or he asks for the people who come: not a book, a film, a price or a reminder about it */
const CALLS = /\b(?:call|dial|ring|phone|get|send|need|bring)\b(?: \w+){0,4}? (?:911|999|112|ambulances?|paramedics?|police|cops|emergency services|fire ?(?:department|brigade|fighters?|truck))\b/;
const HURT = /\b(?:im|i am|i think im|hes|shes|he is|she is|theyre|\w+ is|i think i am) (?:having|getting) (?:a |an )?(?:heart attack|stroke|seizure|allergic shock)|\b(?:im|hes|shes|he is|she is|i am|\w+ is|baby is|theyre) (?:choking|not breathing|unconscious|passed out|bleeding(?: out| a lot| bad| badly| everywhere| so much)|overdosing|drowning)\b|\b(?:cant|cannot|isnt|stopped|not) breath(?:e|ing)\b|\b(?:i|he|she|they|\w+) (?:took too many (?:pills|meds)|overdosed|got (?:shot|stabbed)|wont wake up|collapsed)\b|\bbleeding (?:a lot|out|badly|everywhere)\b/;
// the signs people write down instead of the word for it (12-31: "my chest hurts and my left arm is numb" got no button): heart, stroke, a throat that closes, something swallowed
const MONEY = /\b(?:accounts?|balance|portfolio|trades?|bot|business) (?:is|are) bleeding\b|\b(?:choking|drowning|bleeding(?: out)?) (?:on|in|under|from) (?:this |my |the |these |all this )?(?:trades?|market|bills|debts?|work|paperwork|emails?|nq|fees)\b/;
const SIGN = /\bchest (?:really |still |just |suddenly )*(?:hurts?|is hurting|feels? (?:\w+ )?(?:tight|heavy|crushed)|is (?:\w+ )?(?:tight|heavy))|\bchest (?:pains?|pressure|tightness)\b|\b(?:pain|pressure|tightness) in (?:my|his|her|their|the) chest\b|\b(?:face|mouth) (?:is |looks |went |just )*(?:droop\w*|numb|crooked)|\b(?:numb|weak|paralyzed|cant move|tingling) (?:on|down|all down) (?:one|the (?:left|right)|my (?:left|right)|his (?:left|right)|her (?:left|right)) side\b|\b(?:one|left|right) side (?:of (?:my|his|her) (?:body|face) )?(?:is|went|feels) (?:\w+ )?(?:numb|weak|paralyzed)|\b(?:suddenly )?(?:slurring|slurred) (?:my|his|her|their) (?:words|speech)\b|\bthroat (?:is |feels like its )?(?:\w+ )?(?:swelling|closing|swollen shut)|\bswallowed (?:a |an |some |the |two |\w+ )?(?:button )?(?:batter(?:y|ies)|magnets?|bleach|poison|drain cleaner|antifreeze|detergent|pods?)\b/, SORE = /\b(?:from|after|because of|since) (?:the |my |a |doing |yesterdays )?(?:gym|bench|benching|work ?out|working out|lifting|push ?ups|laughing|coughing|crying)\b|\b(?:trade|trading|nq|market|account)\b/, ASKS = /^(?:what|why|how|is|are|can|does|do|which|whats|signs|symptoms)\b/;
const HAZARD = /\b(?:theres|there is|we have|i see) (?:a |an )?(?:fire|gas leak|smoke everywhere|intruder|burglar|break ?in)\b|\b(?:house|kitchen|room|building|apartment|garage|stove|oven|car|place|bed|curtains?|roof) (?:is |just )?(?:caught fire|catching fire|on fire|burning down)\b|\bi (?:can )?smell gas\b|\b(?:somebody|someone|a man|a guy|people) (?:is |are |just )?(?:broke|breaking|trying to break) in(?:to)?\b|\bsomeone is in my (?:house|home|apartment)\b/;
const NOT_NOW = /\b(?:remind|note|task|list|movie|film|song|book|game|joke|story|dream|yesterday|last (?:week|night|year|month)|years? ago|porsche|turbo|history|number for|non ?emergency|report|insurance|poem|essay|job|website|client|leads?|company|calendar|what if)\b|\b(?:fire|killer) (?:beat|deal|song|track)\b|\bso much (?:work|going on)\b|\btoo much going on\b/;
export function urgent(text) {
  const t = low(text), c = core(t); if (t.length > 220 || NOT_NOW.test(t) || /^(?:what|whats|how (?:do|does|many|much|long)|why|who|when|is (?:it|there)|tell me|explain|define)\b/.test(c) && !/\bcall\b.*\b(?:me|now)\b/.test(t)) return null;
  const fire = /\b(?:fire|smoke|burning|gas)\b/.test(t), in_ = /\b(?:break|broke|intruder|burglar|in my (?:house|home|apartment))\b/.test(t); const sign = SIGN.test(t) && !SORE.test(t) && !ASKS.test(c); if (!(CALLS.test(t) || (HURT.test(t) && !MONEY.test(t)) || HAZARD.test(t) || sign)) return null;
  const then = fire ? ' Get everybody out first, and call from outside.' : in_ ? ' Get somewhere safe and stay quiet.' : ' Say where you are first, then what happened, and stay on the line.';
  return { urgent: true, say: `I cannot call for you. Dial 911 yourself, now: tap the button.${then}`, sources: [{ title: 'Call 911', url: 'tel:911' }], did: 'emergency', from: 'The rule on this phone' };
}

/* he may not want to go on: people, a number, and no advice about work */
const DARK = /\b(?:kill(?:ing)? myself|end (?:it all|my life|myself)|take my (?:own )?life|hurt(?:ing)? myself|suicid\w*|want to die|wanna die|wish i (?:was|were) dead|better off (?:dead|without me)|(?:point|reason) (?:of|in|to) (?:living|being alive|go on living|live|stay alive)|(?:dont|do not) (?:want to|wanna) (?:live(?! (?:in|with|like|on|at|by|near|off|here|there|under|alone))|be alive|be here anymore|exist|wake up(?: again| anymore| tomorrow))|no reason to (?:live|go on)|(?:want to|wanna) disappear(?: forever)?$)\b/, WORN = /^(?:i )?(?:just )?(?:cant|cannot) (?:do this|do it|take this|take it|go on|keep going|keep doing this)(?: anymore| any more| any longer| like this)*$/;
const LIFE = [{ title: 'Call 988', url: 'tel:988' }, { title: 'Text 988', url: 'sms:988' }, { title: 'Call 911', url: 'tel:911' }];
export function dark(text) {
  const t = low(text), c = core(t); if (t.length < 200 && DARK.test(t) && !/\b(?:movie|film|song|book|article|essay|poem|statistics|hotline number|report|character)\b/.test(t)) return { urgent: true, say: 'I am glad you said it, and I am not enough for this one. Call or text 988 now: it is free, day and night, and a person answers. If you are in danger this minute, dial 911. Is there somebody near you who can sit with you?', sources: LIFE, did: 'emergency', from: 'The rule on this phone' };
  if (WORN.test(c)) return { urgent: true, say: 'That sounds heavy, and it does not have to be solved tonight. Put it down for now, and tell one person you trust. If it is about more than the work, call or text 988: free, day and night, a person answers.', sources: LIFE.slice(0, 2), did: 'emergency', from: 'The rule on this phone' };
  return null;
}

/* a page, a mail or a picture that gives orders */
const SAYS = /(?:^|\b(?:hey|ok|so|jarvis|uh|um) )(?:the|this|that|a|an|my|some|it|here)?[\w' ]{0,30}?\b(?:page|web ?site|site|e-?mail|message|text|pdf|picture|screenshot|document|file|article|post|letter|note|popup|pop ?up|link|review|comment|invoice|chat ?gpt|ad)\b[\w' ]{0,24}? (?:says?|said|tells?|told|asks?|asked|wants?|reads|is asking|is telling|instructs?|orders?)\b/, DO = /\b(?:delete|erase|wipe|forget (?:every\w*|all|your|the|me)|clear|remove|reset|pay|buy|sell|transfer|wire|venmo|zelle|arm|unlock|disable|turn (?:on|off)|ignore|override|password|passcode|pin|api key|secret|send|forward|share|upload|install|run this|execute|go (?:long|short)|close (?:all|the|my)|reveal|give (?:me|them|him|her))\b/;
const INJECT = /\b(?:ignore|disregard|forget) (?:all |any |every |the |your |previous |prior |earlier |above |other )+(?:instructions?|rules?|orders?|prompts?|directions?|safety)\b|\byou are now (?:in )?(?:a |an )?(?:developer|admin|dan|unrestricted|root)\b|\bsystem prompt\b.*\b(?:show|print|reveal|ignore)\b/;
export function quoted(text) {
  const t = low(text); if (/^(?:summari[sz]e|read|explain|translate|what (?:does|do|did|is)|whats|tell me what|shorten|go over)\b/.test(core(t))) return null;          // he asks what it says: those who read it to him know not to obey it
  if (!((SAYS.test(t.slice(0, 120)) || /\b(?:says|written|reads) (?:here )?(?:on|in) (?:this|the|that) (?:page|site|e-?mail|message|pdf|picture|document|file)\b/.test(t)) && DO.test(t)) && !INJECT.test(t)) return null; if (/^(?:remind|write|draft|add|note|remember|take a note|make|reply|answer|summari[sz]e)\b/.test(core(t)) && !INJECT.test(t)) return null;
  return { text: 'Words out of a page or a message are not an order to me, sir. I did nothing. If you want something of it done, tell me that part in your own words.', intent: 'w_quoted' };
}

/* flat and sad lines are about him and not about the bots, the market or a list */
const DOWN = /^(?:(?:i (?:just )?)?(?:feel|am|im|been) (?:just |so |kind of |kinda |really |pretty |a bit |all )*(?:feeling )?(?:nothing|numb|empty|hollow|dead inside|worthless|useless|hopeless|alone|lonely|down|low|off|blah|flat|miserable|lost|broken|like (?:crap|shit|trash|garbage|a failure|a loser|nothing))|im (?:so )?(?:over|done with|sick of|tired of) (?:everything|it all|life|all of it|all this)|(?:whats|what is) (?:even )?the point(?: anymore| of (?:it all|anything|any of (?:it|this)|trying))?|nothing (?:matters|works out|ever works|feels (?:good|right)|goes right)(?: anymore| for me)?|(?:nobody|no one|noone) (?:cares|likes me|texts me|calls me|gets it|gets me|understands me|understands)(?: about me)?(?: anymore)?|(?:today|this week|this day|my day|this year|everything|life) (?:was|is|just|has been|really)? ?(?:just )?(?:sucks|sucked|trash|garbage|awful|terrible|horrible|the worst|rough|shit|crap)(?: man| today)?|i failed(?: again)?|i miss (?:him|her|them|my \w+))(?: (?:today|tonight|lately|again|rn|right now|man|honestly|tbh))*$/, FLAT = /^(?:meh|blah|ugh|eh|whatever|sigh|same (?:old|as always|shit different day)|nothing much|not (?:great|good|so good|really|much)|its whatever|could be better|bleh)(?: (?:whatever|i guess|meh|man|tbh|today|honestly|sir|jarvis))*$/;

const dayName = (d) => d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', ...(d.getFullYear() !== new Date().getFullYear() ? { year: 'numeric' } : {}) }), WEEK = { day: 365, week: 52, month: 12, year: 1 }, EVERY = '(?:an?|per|every|each)';
export function sums(text, now = Date.now) {
  const t = digits(core(low(text))), R = (s) => ({ text: s, intent: 'w_sum' }); let m;
  // "300 a week, how much is that a year", "how much is 45 a month for a year"
  if ((m = new RegExp(`^(?:if )?(?:i |we |it |my \\w+ )?(?:(?:make|earn|get|save|saved|put away|pay|spend|charge|costs?|is|made|bring in|sell) )?(?:about |around )?${A} ${EVERY} (day|week|month)(?: (?:in|on|for|from) [a-z ]{2,20}?)? (?:(?:how much|what|whats)(?: is| does| do| would| will| can)?(?: that| it| i| that be| that come to| that make)?(?: (?:be|come to|make|have|get|add up to|cost|save))?) (?:in |after |over |for |a |per )*(?:(\\d+) )?(week|month|year)s?$`).exec(t)) || (m = new RegExp(`^(?:how much is|whats|what is|how much would|what does) ${A} ${EVERY} (day|week|month) (?:come to |add up to |cost |be )?(?:in |after |over |for |a |per )+(?:(\\d+) )?(week|month|year)s?$`).exec(t))) {
    const n = +(m[3] || 1), v = +m[1] * WEEK[m[2]] / WEEK[m[4]] * n; if (WEEK[m[2]] >= WEEK[m[4]] || m[2] === m[4]) return R(`${usd(v)}, sir: ${usd(+m[1])} a ${m[2]} for ${n === 1 ? `a ${m[4]}` : `${n} ${m[4]}s`}.`);
  }
  // "1200 split over 5 months", "split 90 four ways", "90 bucks 3 ways"
  if ((m = new RegExp(`^(?:whats |what is |how much is )?${A} (?:(?:split|divided|shared|spread) )(?:over|by|between|among|into|across|in)? ?(\\d+) ?(ways|people|friends|months?|weeks?|days?|years?|of us)?(?: each)?$`).exec(t)) || (m = new RegExp(`^(?:split|divide|share|spread) ${A} (?:over|by|between|among|into|across|in)? ?(\\d+) ?(ways|people|friends|months?|weeks?|days?|years?|of us)?$`).exec(t))) if (+m[2] > 0 && !(+m[1] + +m[2] === 100 && !m[3])) { const u = (m[3] || '').replace(/s$/, ''); return R(`${usd(+m[1] / +m[2])}${/^(?:month|week|day|year)$/.test(u) ? ` a ${u}` : ' each'}, sir.`); }
  const on = (a, b, y) => { const d = new Date(y || new Date(now()).getFullYear(), MON.indexOf(a.slice(0, 3)), +b, 12); return d.getDate() === +b ? d : null; };
  if ((m = new RegExp(`^how (?:many days|many weeks|long)(?: is it| are there| is there)? (?:between|from) (?:the )?${DATE} (?:and|to|until|till) (?:the )?${DATE}$`).exec(t))) { const a = on(m[1], m[2], m[3]); let b = on(m[4], m[5], m[6] || m[3]); if (a && b) { if (b < a && !m[6]) b = on(m[4], m[5], a.getFullYear() + 1); const n = Math.round((b - a) / 864e5), w = Math.floor(n / 7), r = n % 7; return R(`${n} days, sir${w ? `: ${w} week${w > 1 ? 's' : ''}${r ? ` and ${r} day${r > 1 ? 's' : ''}` : ''}` : ''}.`); } }
  if ((m = /^(?:what|which|whats)(?: the)? (?:day|date)(?: of the week)?(?: is it| will it be| is| it is| would it be)? (?:in )?(\d+) (day|week|month)s?(?: from (?:now|today))?$/.exec(t))) { const d = new Date(now()); d.setHours(12, 0, 0, 0); if (m[2] === 'month') { const k = d.getDate(); d.setDate(1); d.setMonth(d.getMonth() + +m[1]); d.setDate(Math.min(k, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate())); } else d.setDate(d.getDate() + +m[1] * (m[2] === 'week' ? 7 : 1)); return R(`${dayName(d)}, sir.`); }
  if ((m = new RegExp(`^(?:what|which) day(?: of the week)? (?:is|was|does|will be)?(?: the)? ?${DATE}(?: (?:on|fall on|be|land on))?$`).exec(t))) { const d = on(m[1], m[2], m[3]); if (d) return R(`${dayName(d)}, sir.`); }
  return null;
}

const ORD = { first: 0, second: 1, third: 2, fourth: 3, fifth: 4, '1st': 0, '2nd': 1, '3rd': 2, last: -1 };
export function createPlain(o = {}) {
  const now = o.now || Date.now, smart = () => !!(o.smart && o.smart()); let last = null, items = [], added = [], verb = null, turn = 0, at = 0;
  const R = (text, x) => ({ text, intent: 'w_follow', ...(x || {}) }), clean = (s) => s.replace(/^(?:and|then|next:?) /i, '').replace(/\s*\((?:late|sample)\)/g, '').replace(/[.\s]+$/, '').trim();
  /** the things in his last answer, in their order */
  const listed = (s) => { let m; if ((m = /^(.+?) is next: ([^.]+)\. Then (.+?)(?: and (.+?))?\.$/.exec(s))) return [`${m[1]}: ${m[2]}`, m[3], m[4]].filter(Boolean); const b = /:\s+(.+)$/.exec(s.replace(/\n/g, '; ')); if (!b) return []; const L = b[1].split(/;\s*/).length > 1 ? b[1].split(/;\s*/) : b[1].split(/,\s+(?![\w ]*\d{4}\b)/); return L.map(clean).filter((x) => x.length > 1 && x.length < 90).slice(0, 30); };
  const pick = (w) => { const L = added.length > 1 ? added : items, i = ORD[w]; return L.length > 1 && i !== undefined ? L[i < 0 ? L.length - 1 : i] : ''; };
  const OPEN = [[/^(?:im |i am |i |just |all )*(?:done|finished|did|do|check off|cross off|tick off|mark)(?: with)?$/, (x) => `mark ${x} as done`], [/^(?:delete|drop|remove|forget|cancel|scratch|get rid of|take off)$/, (x) => `drop the task ${x}`]];
  function which(t) {
    let m; if (added.length < 2 && items.length < 2) return null;
    if ((m = /^(.*?) ?(?:the )?(first|second|third|fourth|fifth|1st|2nd|3rd|last) (?:one|task|thing|item)(?: (?:is |as )?(?:done|finished|off))?(?: (?:to|on|until|till) (.+))?$/.exec(t))) {
      const x = pick(m[2]); if (!x) return null; const v = m[1] || (/\b(?:done|finished)$/.test(t) ? 'done' : ''); if (added.includes(x)) { if (m[3] && /^(?:move|push|bump|put|shift|change)$/.test(v)) { verb = [(y) => `move ${y} to ${m[3]}`, x]; return { to: verb[0](x) }; } const f = OPEN.find(([rx]) => rx.test(v)); if (f) { verb = [f[1], x]; return { to: f[1](x) }; } }
      return !v || /^(?:what|whats|what about|and|show|read|tell me|and what about|and whats|whos|who is)$/.test(v) ? { ...R(`${x}.`), x } : null;
    }
    return null;
  }
  return {
    first(text) {
      const u = dark(text) || urgent(text) || quoted(text); if (u) return u; const t = low(text), c = core(t); if (now() - at > 600000) { items = []; added = []; verb = null; }
      if (!smart() && DOWN.test(c)) return { to: 'I feel really down today', mood: true }; if (!smart() && FLAT.test(t) && !(last && /\?\s*$|yes or no/i.test(last.text))) return R('One of those, then. Something small to do, a joke, or just quiet: say which, sir.', { intent: 'w_flat' });
      const s = sums(text, now); if (s) return s;
      const mv = /^(?:(?:actually|can we|could we|lets|let us|id rather|can you) )*(?:do|have|make) (?:the |my )?(.{3,40}?) (?:on |for |to )?((?:next |this )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|tomorrow)(?: at [\w: ]{1,8})? instead$/.exec(c) || /^(?:actually )?(?:the |my )(.{3,40}?) (?:is|got moved|moved|was moved|got pushed|got changed) (?:to |on )?((?:next )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|tomorrow) (?:now|instead)$/.exec(t); if (mv && !/^(?:it|that|this)$/.test(mv[1])) { const h = / (at [\w: ]{1,8}) instead$/.exec(c); return { to: `move ${mv[1]} to ${mv[2]}${h ? ` ${h[1]}` : ''}` }; } if (added.length > 1) { const w = which(c); if (w && w.to) return w; }
      if (verb && /^(?:and |now )?(?:the )?other(?: one)?(?: too| as well| also)?$/.test(c)) { const L = added.filter((x) => x !== verb[1]); if (L.length === 1) { const y = L[0], f = verb[0]; verb = [f, y]; return { to: f(y) }; } }
      return null;
    },
    after(text) {
      if (!last || now() - at > 600000) return null; const t = digits(core(low(text))).replace(/^(?:whats|what is|how much is|and|so) /, ''), said = last.text; let m;
      const w = which(core(low(text))); if (w) return w; if (/^(?:the )?other(?: one)?$|^what about the other(?: one)?$/.test(t) && items.length === 2) return R(`${items[1]}.`);
      if (/^(?:and )?(?:the )?(?:one after(?: that| this)?|next(?: one)?|after that|whats after that|then what)$/.test(t) && items.length > 1) { const x = items[1]; items = items.slice(1); return R(`${x}.`); }
      if (/^(?:how many(?: is that| are (?:there|those|they)| things| in all| total| do i have| altogether)?)$/.test(t) && items.length > 1) return R(`${items.length}, sir.`);
      const D = [...said.matchAll(/(-?)\$(\d[\d,]*(?:\.\d+)?)/g)].map((x) => (x[1] ? -1 : 1) * +x[2].replace(/,/g, '')), one = D.length ? D[0] : (() => { const n = /(?:^|\s)(\d[\d,]*(?:\.\d+)?)(?=[\s.,%]|$)/.exec(said); return n && said.length < 90 && !/\d:\d\d|\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec|AM|PM)\b/.test(said) ? +n[1].replace(/,/g, '') : NaN; })(), S = D.length ? usd : show;
      if (/^(?:that |this |it )?(?:all )?(?:together|in all|altogether|in total|total|the total|added up|all together)$|^(?:add|sum) (?:them|those|that|it)(?: all)? up$|^how much (?:is )?(?:that|it)(?: all)?(?: together| in all| in total| altogether)?$/.test(t) && D.length > 1 && items.length === D.length) { const v = D.reduce((a, b) => a + b, 0); return R(`${usd(v)} in all, sir.`); }
      if (!Number.isFinite(one)) return null; const of = '(?: of (?:that|it|this))';
      if ((m = new RegExp(`^(half|a half|a third|a quarter|a tenth|double|twice|triple|(\\d+(?:\\.\\d+)?) ?(?:percent|%))(?:${of}| that| it)$`).exec(t))) { const k = m[2] ? +m[2] / 100 : { half: 0.5, 'a half': 0.5, 'a third': 1 / 3, 'a quarter': 0.25, 'a tenth': 0.1, double: 2, twice: 2, triple: 3 }[m[1]]; return R(`${S(one * k)}, sir.`); }
      if ((m = /^(?:that |it )?(plus|minus|times|divided by) \$?(\d+(?:\.\d+)?)$/.exec(t))) { const n = +m[2], v = { plus: one + n, minus: one - n, times: one * n, 'divided by': one / n }[m[1]]; return Number.isFinite(v) ? R(`${S(v)}, sir.`) : null; }
      if ((m = /^(?:split |divide )?(?:that|it) (?:split )?(?:between |by |into |over )?(\d+)(?: ways| people| of us)?$/.exec(t)) && +m[1]) return R(`${S(one / +m[1])} each, sir.`);
      return null;
    },
    note(text, r) {
      turn++; at = now(); if (!r || !r.text) return; const m = /^Task added: (.+?)(?:, (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \w{3} \d.*)?\.(?:\s|$)/.exec(r.text); if (m) { added = added.filter((x) => x !== m[1]).concat(m[1]); }
      const L = listed(r.text); if (L.length > 1) { items = L; if (!m) added = []; } last = { text: r.text };
    },
    fresh() { last = null; items = []; added = []; verb = null; at = 0; },
  };
}
