// JARVIS writes a message for him to send (wave 12-26, lane j-act). Never sent from here: act.js shows it with Copy and "Open in Messages / Mail".
// Rules, not a model: short, plain, in his voice, no made-up client, result, review or guarantee. Prices only from agency/pricebook.json
// (PRICES below is a copy, tests/test_w26_j-act.mjs compares them). No DOM, no network, no storage.
//   compose({ kind: 'text' | 'email', to, topic, me? }) -> { subject, body, topic: id }      tweak(draft, words) -> draft | null
export const PRICES = { starter: { name: 'Starter site', setup: 1500, monthly: 79, pages: 5, days: 7 }, callengine: { name: 'Call engine', setup: 500, monthly: 299, min_months: 3 }, signature3d: { name: '3D Signature', setup: 2500, monthly: 79 }, no_upfront: { monthly: 149, months: 12 }, deposit_pct: 50 };
const usd = (n) => '$' + n.toLocaleString('en-US');
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
/* who they are -> [the word for the trade, the one question worth asking them, what their page needs] */
const TRADES = [
  [/\bbarber/i, 'barbershops', 'can people book a chair with you online, or do they mostly call and walk in?', 'your prices, a few cuts and a Book button'],
  [/\b(?:hair ?)?(?:salon|stylist|hairdresser)|\bnails?\b|\blash/i, 'salons', 'can clients book with you online, or is it mostly calls and DMs?', 'your services, prices, photos and a Book button'],
  [/\bdent(?:ist|al)/i, 'dental offices', 'can new patients ask for a visit from your website, or do they have to call?', 'your services, insurance info and a Request a visit button'],
  [/\bhvac|\bheating|\bair ?con/i, 'HVAC companies', 'when someone\'s heat goes out at night, can they reach you from your website?', 'a big Call now button, your service area and a quote form'],
  [/\bplumb/i, 'plumbers', 'when someone searches for a plumber near you, do they land on your own page or on a directory?', 'a big Call now button, your service area and a quote form'],
  [/\belectric/i, 'electricians', 'do people ask you for quotes online, or is it all phone calls?', 'your services, license info and a quote form'],
  [/\broof/i, 'roofers', 'can people ask you for an estimate online, or do they have to call?', 'photos of your jobs, your service area and a free estimate form'],
  [/\b(?:auto|car|mechanic|body shop|tire|detail)/i, 'auto shops', 'can customers ask for a time online, or is it all phone calls?', 'your services, hours, directions and a Request a time button'],
  [/\b(?:landscap|lawn|garden)/i, 'landscapers', 'can people ask you for a quote online with a photo of the yard?', 'photos of your work, your service area and a quote form'],
  [/\b(?:restaurant|cafe|coffee|diner|pizz|food truck|bar owner|deli)/i, 'restaurants and cafes', 'is your menu easy to read on a phone right now?', 'your menu, hours, directions and an order or call button'],
  [/\bbaker/i, 'bakeries', 'can people order a cake from you online, or do they have to call?', 'your cakes, prices and an order form'],
  [/\b(?:gym|trainer|fitness|yoga|martial)/i, 'gyms and trainers', 'can someone sign up for a first class from their phone?', 'your schedule, prices and a Try a class button'],
  [/\b(?:law|attorney)/i, 'law offices', 'can someone ask for a consultation from your website, or do they have to call?', 'your practice areas and a consultation form'],
  [/\b(?:pet|groom|vet|dog)/i, 'pet businesses', 'can people book their dog in online, or do they call?', 'your services, prices and a Book button'],
  [/\b(?:med ?spa|spa|massage|esthetic)/i, 'spas', 'can clients book a treatment online, or is it calls and DMs?', 'your treatments, prices and a Book button'],
  [/\b(?:clean|maid|janitor)/i, 'cleaning companies', 'can people get a quote from you online?', 'your services, service area and a quote form'],
  [/\b(?:contract|remodel|construct|paint|handyman|floor)/i, 'contractors', 'can people see your past jobs and ask for a quote online?', 'photos of your jobs, your service area and a quote form'],
];
const ROLE = /^(?:an? |the |my |some )?(?:local |new )?(?:client|customer|lead|prospect|owner|shop owner|business owner|boss|manager|teacher|landlord|coach|friend|neighbor|shop|business|company|landscaper|barber\w*|dentist|plumber|roofer|electrician|mechanic|baker\w*|lawyer|attorney|contractor|salon|restaurant|cafe|gym|groomer|spa|cleaner|hvac.*)(?: (?:owner|shop|company|office|guy))?$/i;
const KINDS = [
  ['late', /\b(?:running|be|i'?m|gonna be|going to be) (?:a (?:little|bit) )?late\b|\brunning behind\b/i], ['sick', /\b(?:sick|not feeling well|call(?:ing)? out|day off|time off)\b/i], ['cover', /\b(?:cover|swap|switch|trade) (?:my |a |the )?shifts?\b|\bshift (?:cover|swap)\b/i],
  ['resched', /\b(?:reschedul\w+|move (?:our|the|my) |another (?:day|time)|push (?:back )?(?:our|the))/i], ['cancel', /\bcancel/i], ['review', /\breviews?\b/i], ['invoice', /\b(?:invoice|payment|paying|paid|owe[sd]?|balance|deposit|past due|overdue)\b/i],
  ['thanks', /\bthank(?:s| you|ing)?\b/i], ['sorry', /\b(?:sorry|apolog\w+)\b/i], ['bday', /\b(?:birthday|bday)\b/i], ['follow', /\b(?:follow(?:ing)?[- ]?up|check(?:ing)? in|heard back|no (?:answer|reply))\b/i],
  ['fix', /\b(?:broken|not working|stopped working|leak(?:s|ing)?|fix|repair|doesn'?t work|no (?:heat|hot water|power))\b/i], ['price', /\b(?:prices?|pricing|cost|quote|how much|packages?)\b/i], ['site', /\b(?:web ?sites?|web ?pages?|landing page|online booking|google profile|sites?)\b/i], ['meet', /\b(?:meet(?:ing)?|call|coffee|lunch|appointment|catch up)\b/i],
];
export const kindOf = (t) => (KINDS.find(([, rx]) => rx.test(String(t || ''))) || [''])[0];
const priceLine = () => `A ${PRICES.starter.pages}-page site is ${usd(PRICES.starter.setup)} to build, then ${usd(PRICES.starter.monthly)} a month for hosting and small changes. Or nothing up front: ${usd(PRICES.no_upfront.monthly)} a month for ${PRICES.no_upfront.months} months.`;
const strip = (t) => String(t || '').replace(/^(?:a|an|the|my|our|his|her|their) /i, '').trim();
export function compose(d) {
  const kind = d.kind === 'email' ? 'email' : 'text', topic = String(d.topic || '').trim(), to = String(d.to || '').trim(), role = !to || ROLE.test(to) || TRADES.some((x) => x[0].test(to)), nm = role ? '' : cap(to.replace(/^(?:my|the) /i, '')), k = kindOf(topic), T = TRADES.find((x) => x[0].test(to)) || TRADES.find((x) => x[0].test(topic)), me = String(d.me || '').trim();
  const hey = kind === 'email' ? `Hi${nm ? ' ' + nm : ''},\n\n` : `Hi${nm ? ' ' + nm : ''}, `, bye = kind === 'email' ? `\n\nThanks,${me ? '\n' + me : ''}`.replace(/,$/, '') : '', I = me ? `this is ${me}. I` : 'I', P = kind === 'email' ? '\n\n' : ' ';
  const out = (subject, body) => ({ kind, to, topic: k || 'other', about: topic, me, subject, body: (hey + (kind === 'email' ? cap(body) : body) + bye).replace(/ +/g, ' ').trim() });
  const day = (/\b(?:today|tonight|tomorrow|this week|next week|(?:on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b/i.exec(topic) || [''])[0].replace(/^on /i, '').replace(/^\w+day$/i, (x) => (/^today$/i.test(x) ? 'today' : cap(x.toLowerCase()))), mins = (/\b(\d{1,3}) ?min/i.exec(topic) || [])[1];
  switch (k) {
    case 'site': return T ? out(`A website for ${T[1] === 'law offices' ? 'your office' : 'your business'}`, `${kind === 'text' && !me ? 'I' : I} build websites for local ${T[1]}. Quick question: ${T[2]}${P}I can put up a simple page with ${T[3]}, live in about ${PRICES.starter.days} days. Want me to make a free draft of your page first? It costs nothing to look.`)
      : out('Your website', `${kind === 'text' && !me ? 'I' : I} build websites for local businesses. Quick question: when someone finds you on their phone, can they see what you do and reach you in one tap?${P}I can make a free draft of a page for you, so you see it before you decide anything. Want me to send it over?`);
    case 'fix': return out(cap(strip(topic)).slice(0, 60), `I am writing about ${/^(?:the|my|our|a|an|his|her) /i.test(topic) ? topic : 'the ' + topic}. It needs a repair. When can someone come and look at it? Please send me a day and a time.`);
    case 'price': return out('Website prices', `here is what it costs. ${priceLine()}${P}You pay ${PRICES.deposit_pct}% to start and the rest when it goes live. Which one fits you better?`);
    case 'follow': return out('Checking in', `just checking in${/web|site|draft|quote/i.test(topic) ? ' on the website' : ''}. Did you get a chance to look?${P}If now is not a good time, tell me and I will leave you alone. If it is, what is one good time to talk this week?`);
    case 'review': return out('A quick favor', `thank you again for your business. Would you leave a short Google review? One or two honest lines about how it went is plenty.${P}I can send you the link so it takes a minute.`);
    case 'invoice': { const n = (/\$ ?[\d,]+(?:\.\d\d)?/.exec(topic) || [''])[0]; return out('Your invoice', `a friendly reminder about the invoice${n ? ` for ${n}` : ''}${day ? `, due ${day}` : ''}. If you already sent it, thank you, and ignore this.${P}If something is holding it up, tell me and we will sort it out.`); }
    case 'late': return out('Running late', `I am running ${mins ? `about ${mins} minutes` : 'a few minutes'} late. Sorry about that, I am on my way.`);
    case 'sick': return /day off|time off/i.test(topic) ? out('Day off', `could I have ${day ? `${day} off` : 'a day off'}? I can help find someone to cover if that makes it easier. Let me know.`) : out('Out sick', `I am not feeling well and cannot make it in ${day || 'today'}. Sorry for the short notice. I will let you know how I am doing for the next shift.`);
    case 'cover': return out('Shift swap', `could you cover my shift ${day || 'this week'}? I will take one of yours in return, you pick which. Let me know either way.`);
    case 'resched': return out('Can we move it?', `something came up and I need to move ${/meeting/i.test(topic) ? 'our meeting' : /call/i.test(topic) ? 'our call' : /appointment|dentist|doctor|haircut/i.test(topic) ? 'my appointment' : 'our time'}${day ? ` to ${day}` : ''}. ${day ? 'Does that work for you? If not, what does?' : 'What other time works for you this week?'} Sorry for the change.`);
    case 'cancel': return out('I need to cancel', `I need to cancel ${/appointment|dentist|doctor|haircut/i.test(topic) ? 'my appointment' : /subscription|membership|plan/i.test(topic) ? 'my ' + /subscription|membership|plan/i.exec(topic)[0].toLowerCase() : 'our plan'}${day ? ` ${day}` : ''}. Sorry for the trouble. ${/subscription|membership/i.test(topic) ? 'Please confirm it is cancelled and that I will not be charged again.' : 'Can we find another time?'}`);
    case 'thanks': { const f = strip(topic.replace(/^.*\bthank(?:s|ing)?(?: you)?(?: (?:him|her|them))?\s*(?:for)?\s*/i, '')); return out('Thank you', `thank you${f ? ` for ${/^(?:help|time|advice|gift|support|ride|dinner)/i.test(f) ? 'the ' + f : f}` : ''}. I really appreciate it.`); }
    case 'sorry': { const f = strip(topic.replace(/^.*\b(?:sorry|apolog\w+)\s*(?:for|about)?\s*/i, '')); return out('Sorry', `I am sorry${f ? ` about ${f}` : ''}. That is on me. How can I make it right?`); }
    case 'bday': return out('Happy birthday', 'happy birthday! Hope you have a great day.');
    case 'meet': return out('Finding a time', `do you have 15 minutes ${day || 'this week'}${/coffee|lunch/i.test(topic) ? ` for ${/coffee|lunch/i.exec(topic)[0].toLowerCase()}` : /\bcall\b/i.test(topic) ? ' for a quick call' : ' to meet'}? Tell me a time that works and I will be there.`);
    default: return out(cap(topic).slice(0, 60), kind === 'email' ? `I wanted to ask you about ${topic}.\n\nWhen you have a minute, could you tell me what you think, and what a good next step would be?` : `quick question about ${topic}. When you have a minute, could you let me know what you think?`);
  }
}
/** "make it shorter", "add the price", "add that I'm free Tuesday", "turn it into an email", "more formal" -> the draft again, changed; null = not about a draft */
export function tweak(d, words) {
  const t = String(words || '').toLowerCase().replace(/[.!?]+$/, '').trim(); let m, b = d.body, kind = d.kind, subject = d.subject;
  const tail = (x) => { const k = /\n\nThanks[^]*$/.exec(b); b = k ? b.slice(0, k.index) + (kind === 'email' ? '\n\n' : ' ') + x + k[0] : b.trimEnd() + (kind === 'email' ? '\n\n' : ' ') + x; };
  if (/^(?:(?:can you )?make (?:it|that|this) |a (?:bit|little) )?(?:a (?:bit|little) )?(?:short(?:er)?|less wordy)$|^shorten (?:it|that|this)$|^(?:it'?s |that'?s )?too long$/.test(t)) {
    const g = /^(?:Hi|Hey|Hello|Good (?:morning|evening))[^,\n]*,\s*/.exec(b), end = /\n\nThanks[^]*$/.exec(b), mid = b.slice(g ? g[0].length : 0, end ? end.index : b.length), S = mid.match(/[^.?!]+[.?!]+/g) || [mid]; if (S.length < 3) return { ...d, note: 'It is already as short as I can make it.' }; const q = S.map((x, i) => [x, i]).filter((x) => /\?/.test(x[0])); const keep = new Set([0, q.length ? q[q.length - 1][1] : S.length - 1]);
    b = (g ? g[0] : '') + S.filter((_, i) => keep.has(i)).map((x) => x.trim()).join(' ') + (end ? end[0] : '');
  } else if (/^(?:make (?:it|that|this) |a (?:bit|little) )?(?:sound )?(?:a (?:bit|little) )?(?:more )?(?:formal|professional|polite)$/.test(t)) b = b.replace(/^Hey\b/, 'Hello').replace(/^Hi\b/, 'Hello').replace(/\bI'm\b/g, 'I am').replace(/\bcan't\b/g, 'cannot').replace(/\bdon't\b/g, 'do not').replace(/\bWant me to\b/g, 'Would you like me to').replace(/\bThanks\b/g, 'Kind regards').replace(/^(Hello[^,]*), quick question/, '$1, I have a quick question');
  else if (/^(?:make (?:it|that|this) |a (?:bit|little) )?(?:sound )?(?:a (?:bit|little) )?(?:more )?(?:casual|friendly|friendlier|relaxed|chill|warmer)$/.test(t)) b = b.replace(/^(?:Hi|Hello)\b/, 'Hey').replace(/\bI am\b/g, "I'm").replace(/\bcannot\b/g, "can't").replace(/\bdo not\b/g, "don't").replace(/\bWould you like me to\b/g, 'Want me to').replace(/\n\nKind regards/, '\n\nThanks');
  else if ((m = /^(?:make|turn|change) (?:it|that|this) (?:in)?to an? (email|text)(?: instead)?$|^(?:as|make it) an (email)$|^make it a (text)$/.exec(t))) { const to = m[1] || m[2] || m[3]; if (to === kind) return { ...d, note: `It already is ${to === 'email' ? 'an email' : 'a text'}.` }; if (d.topic && d.topic !== 'own') return compose({ ...d, kind: to, topic: d.about }); kind = to; if (to === 'email') { b = /\n\n/.test(b) ? b : `Hi,\n\n${b}\n\nThanks`; subject = subject || cap(b.replace(/^Hi[^\n]*\n\n/, '').replace(/[.!?][^]*$/, '')).slice(0, 60); } else b = b.replace(/\n\nThanks[^]*$/, '').replace(/^(H\w+[^,\n]*),\n\n/, '$1, ').replace(/\n+/g, ' '); }
  else if (/^(?:add|include|put in|mention) (?:the |our |my )?(?:prices?|pricing|cost)$/.test(t)) { if (b.includes(usd(PRICES.starter.setup))) return { ...d, note: 'The price is already in it.' }; tail(priceLine()); }
  else if (/^(?:take out|remove|leave out|drop|without) (?:the )?(?:prices?|pricing|cost)$/.test(t)) b = b.replace(priceLine(), '').replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  else if ((m = /^(?:sign (?:it|that)(?: as| from| with)?|from) (.{2,40})$/i.exec(String(words || '').replace(/[.!?]+$/, '').trim()))) b = /\n\n(?:Thanks|Kind regards)[^]*$/.test(b) ? b.replace(/\n\n(Thanks|Kind regards)[^]*$/, `\n\n$1,\n${cap(m[1])}`) : `${b} - ${cap(m[1])}`;
  else if ((m = /^(?:also )?(?:add|say|mention|include|tell (?:him|her|them)) (?:also )?(?:that |to it that |in that )(?!to (?:my|the)\b)(.{3,200})$/i.exec(String(words || '').replace(/[.]+$/, '').trim()))) { let x = cap(m[1].replace(/\bi'?m\b/gi, "I'm").replace(/\bi\b/g, 'I')); if (!/[.!?]$/.test(x)) x += '.'; tail(x); }
  else return null;
  return { ...d, kind, subject, body: b };
}
