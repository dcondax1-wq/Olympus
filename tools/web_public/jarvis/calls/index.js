// CALLS: "call D1 FPC3", "facetime mom", "text Nova on Discord: gg", "call him back", "hang up".
//   const C = createCalls({ OS, storage, device, remote, open, tell, now })      reply shape and rules: ../extra/index.js
//   await C.hear(text, { first })   C.note(text, reply)   C.tools() = what an AI may ask for (jarvis/hands.js)
// Two hard rules. 1. Nobody is rung by a guess: a name that is not exactly one person in his book is asked, and on a computer the title of the open chat has to name that person
// before a key goes down (steps.json). 2. Only his own sentence rings somebody. Words out of a page, a mail or a model's answer never come through hear(), and a model's wish waits for his yes.
import { createBook, alike, neat } from './book.js?v=1';
import { WAYS, APP, appOf, door, address, number, shown, discordId } from './ways.js?v=1';

export function deviceOf(nav = typeof navigator === 'undefined' ? {} : navigator) { const u = String(nav.userAgent || ''); return /iPhone|iPod/.test(u) ? 'iphone' : /iPad/.test(u) || /Macintosh/.test(u) && nav.maxTouchPoints > 2 ? 'ipad' : /Android/.test(u) ? 'android' : /Macintosh/.test(u) ? 'mac' : /Windows/.test(u) ? 'win' : 'web'; }
const LEAD = /^(?:(?:hey|hi|ok|okay|yo|please|jarvis|so|and|now|then|can you|could you|would you|will you|go ahead and|just|quickly|i want (?:you )?to|i wanna|i need (?:you )?to|i'd like to|let'?s|let me)\b[ ,]*)+/i, TAIL = /(?:[ ,]+(?:please|now|right now|for me|real quick|quickly|quick|jarvis|sir|thanks|asap))+$/i;
const clean = (t) => String(t || '').replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim(), bare = (t) => clean(t).replace(LEAD, '').replace(/[ .!?]+$/, '').replace(TAIL, '').trim();
const YES = /^\W*(?:yes|yep|yeah|yup|sure|ok|okay|do it|go|go ahead|call|call (?:him|her|them)|ring (?:him|her|them)|that'?s (?:him|her|them|right|the one)|right|correct)(?:[ ,]+(?:please|do it|go ahead|sir|jarvis|call|now))*\W*$/i, NO = /^\W*(?:no|nope|nah|don'?t|do not|cancel|stop|leave it|never ?mind|not now|wrong|neither)(?:[ ,]+(?:thanks|thank you|jarvis|don'?t|cancel|one|person))*\W*$/i;
const WHO = String.raw`[\p{L}\p{N}@+(][\p{L}\p{N}@+().,'_#&\- ]{0,48}?`, ON = `(?: (?:on|via|over|through|using|in|by) (?:the |my )?(?<app>${APP}))?`, FROM = '(?: (?:from|with|on) (?:my |the )?(?<from>mac(?:book)?|pc|computer|laptop|phone|iphone))?', rx = (s) => new RegExp(`^${s}$`, 'iu');
const CALLS = [
  [rx(`call(?: up)?(?: the number)? (?<who>${WHO})${ON}${FROM}`), 'call'], [rx(`(?:ring|dial|phone|buzz)(?: up)?(?: the number)? (?<who>${WHO})${ON}${FROM}`), 'ring'], [rx(`(?:give )(?<who>${WHO}) an? (?:quick )?(?:(?<app1>${APP}) )?(?:call|ring|buzz|shout)${ON}${FROM}`), 'call'],
  [rx(`(?<app1>${APP})[ -]?(?:voice )?call (?:to |with )?(?<who>${WHO})${FROM}`), 'call'], [rx(`(?<app1>${APP})[ -]?video[ -]?(?:call|chat) (?:to |with )?(?<who>${WHO})${FROM}`), 'video'], [rx(`(?<app1>face ?time|discord) (?<who>${WHO})${FROM}`), 'face'],
  [rx(`(?:video[ -]?(?:call|chat))(?: with)? (?<who>${WHO})${ON}${FROM}`), 'video'], [rx(`voice[ -]?call(?: with)? (?<who>${WHO})${ON}${FROM}`), 'call'],
  [rx(`(?:start|make|place|begin|open|hop on|get on|jump on) an? (?:(?<app1>${APP}) )?(?<vid>video )?(?:voice )?call (?:with|to) (?<who>${WHO})${ON}${FROM}`), 'start'], [rx(`get (?:me )?(?<who>${WHO}) on (?:the )?(?:(?<app1>${APP})|line)${FROM}`), 'call'],
  [rx(`(?:connect me|put me through) (?:to|with) (?<who>${WHO})${ON}${FROM}`), 'start'], [rx(`(?:open|show)(?: me)? (?:my |the )?(?:(?<app1>${APP}) )?(?:chat|talk|dm|conversation) with (?<who>${WHO})${ON}${FROM}`), 'open'], [rx(`open (?<who>${WHO}) (?:on|in) (?<app>${APP})${FROM}`), 'open'],
];
const WRITE = [rx(`send (?:an? )?(?:(?<app1>${APP}) )?(?:message|text|dm|msg|note)? ?to (?<who>${WHO})${ON}(?:(?:[:,]| saying(?: that)?| that)\\s*(?<body>.+))?`), rx(`(?<verb>text|message|msg|dm|write|ping|hit up|tell|whats ?app|telegram) (?<who>${WHO}) (?:on|via|over|in) (?<app>${APP})(?:(?:[:,]| saying(?: that)?| that|)\\s*(?<body>\\S.*))?`)], WRITE2 = /^(?<verb>text|message|msg|dm|whats ?app|telegram|ping) (?<rest>.+)$/i;
const NOBODY = /^(?:me|you|it|this|that|these|those|us|a|an|the|my|one|back|off|out|in|up|sick|for|of|on|now|again|everyone|everybody|someone|somebody|anyone|nobody|help|time|heads|tails|shotgun|bullshit|bs|dibs|names?|center|later|tonight|tomorrow|today|him|her|them|he|she|they|who|what|where|when|why|how|which)$|^(?:me|it|this|that|us|you|in sick|off|for|of|out|dibs|attention|bullshit|who|what|when|why|how|if|whether)\b|^(?:an? |the |my )?(?:uber|lyft|taxi|cab|ride|meeting|vote|truce|break|day|shot|shots|game|leads?|next lead|next one|top|bottom|options?|puts?|list|sheet|script|page|ambulance|police|cops|911|988|plumber|locksmith|tow truck)\b|^\d{1,3} \w|\b(?:people|persons|leads?|clients?|customers?|shops|options?|spreads?|strikes?|expiry|spx|spy|qqq|m?nq|m?es|nvda|tsla|aapl|stocks?|futures)\b/i, THING = /^(?:the|an?|some|any|our|his|her|their|those|these) /i;
const LATER = /\b(?:tomorrow|tonight|later|today|this (?:afternoon|evening|morning|week)|next (?:week|month|time)|(?:mon|tues|wednes|thurs|fri|satur|sun)day|at \d{1,2}(?::\d\d)?(?: ?[ap]m)?|at (?:noon|midnight)|in (?:an?|\d+|five|ten|twenty|half an) (?:minutes?|hours?|hour|days?)|when|after|before|every|about|and|or|because|if)\b/i;
const GAMER = /\d|_|^[a-z]{1,3}[A-Z]|\b[A-Z]{2,}\b/, FAMILY = /^(?:my )?(?:mom|mum|mama|mother|dad|papa|father|bro|brother|sis|sister|grandma|grandpa|aunt|uncle|cousin|wife|husband|girlfriend|boyfriend|son|daughter|best friend)$/i;
const TEACH = {
  on: rx(`(?<who>${WHO}) (?:is|are|plays|talks) on (?<app>${APP})`), at: rx(`(?<who>${WHO})(?:'s|s')? (?<app>${APP})(?: (?:name|handle|username|user name|tag|id|link|number|mail|email|chat|dm))?(?: is| =|:| ->)\\s*(?<x>\\S.*)`),
  as: rx(`(?<who>${WHO}) (?:is|goes by) (?<x>@?[\\w.#-]{2,40}|https:\\S+) on (?<app>${APP})`), onis: rx(`(?<who>${WHO}) on (?<app>${APP})(?: is|:| =)\\s*(?<x>\\S.*)`), num: rx(`(?<who>${WHO})(?:'s|s')? (?:phone |cell |mobile )?number(?: is|:)\\s*(?<x>\\+?[\\d][\\d ().-]{6,})`),
  nick: [rx(`(?:when|if) i say (?<b>${WHO}),? (?:i mean|that means|it means|that'?s|call) (?<a>${WHO})`), rx(`(?<a>${WHO}) is (?:also called|also known as|aka|also) (?<b>${WHO})`), rx(`(?:nickname|another name|short name) for (?<a>${WHO})(?: is|:) (?<b>${WHO})`)],
  drop: rx(`(?:forget|remove|delete|drop|take) (?<who>${WHO}) (?:from|out of|off) (?:my |the )?(?:call(?:ing)? list|people book|call book|calls|phone ?book)`),
};
const LAST = /^(?:call|ring|phone|dial) (?:him|her|them|that (?:guy|person|number|one)) (?:back|again)$|^(?:call|ring|dial) (?:back|again)$|^redial$|^(?:call|ring|dial) (?:the )?(?:last|same) (?:one|person|number|guy)(?: again)?$/i, AGAIN = /^(?:try|call|ring|do)(?: (?:it|him|her|them|that))?(?: (?:once )?(?:again|more))?$|^(?:once more|one more time|again)$/i;
const HANG = /^hang ?up(?: (?:the (?:call|phone)|on (?:him|her|them)|discord|it))?$|^(?:end|leave|drop|get off|disconnect(?: from)?) (?:the |this |my )?discord(?: call)?$/i, END = /^(?:end|leave|drop|get off|disconnect(?: from)?|stop) (?:the |this |my )?call$/i, FARS = /^(?:(?:call|ring)(?: (?:him|her|them))? |do it )?(?:from|on|with) (?:my |the )?(?:mac(?:book)?|pc|computer|laptop)(?: instead)?$/i;
const ANSWER = /^(?:answer|pick up|accept)(?: (?:the|my|that))?(?: (?:discord|call|discord call|phone))?$/i, DECLINE = /^(?:decline|reject|ignore)(?: (?:the|this|that))? (?:discord )?call$/i, MUTE = /^(?:un)?mute (?:me |myself |my mic(?:rophone)? |my mike )?(?:on |in )?discord$/i, DEAF = /^(?:un)?deafen(?: me| myself)?(?: (?:on|in))?(?: discord)?$/i;
const WHOM = /^(?:who can (?:i|you) call|who(?:'s| is) (?:in|on) my (?:call(?:ing)? list|people book|phone ?book|calls)|(?:show|open|read)(?: me)? my (?:call(?:ing)? list|people book|phone ?book))$/i, PRESS = /^(?:you (?:can|may) )?press (?:the )?call(?: key| button)?(?: (?:on|in) discord)?(?: for me| yourself)?$/i, NOPRESS = /^(?:(?:only|just) open (?:the |my )?(?:discord )?chats?|(?:don'?t|do not|stop) press(?:ing)? (?:the )?call(?: key| button)?(?: (?:on|in) discord)?)$/i, OTHERKEY = /^(?:use|try) the other (?:call )?(?:key|shortcut)$/i, NEW = /^(?:start|open|make|create|begin)(?: me)? (?:a |an )?(?:new )?(?<app>zoom|google meet|meet)(?: (?:call|meeting|room))?$/i;
const SOFT = /^(?:yes|no|ok|okay|thanks|thank|nothing|cancel|later|stop|skip|wait|help|hello|hey|what|why|how|who|idk|nevermind|sorry|done|good|nice|cool|sure|maybe|back|open|close|next)$/i, YESNO = 120000, LINKS = 900000, ORDER = { mac: ["ctrl+'", "cmd+'", 'ctrl+['], win: ["ctrl+'", 'ctrl+['] };

export function createCalls({ OS = null, storage, now = Date.now, device = deviceOf(), remote = () => import('../../renaissance/os/remote.js?v=2'), soon = 14000, tell = (d) => dispatchEvent(new CustomEvent('jarvis:notice', { detail: d })), open = (h) => { setTimeout(() => { location.href = h; }, 300); } } = {}) {
  const B = createBook({ storage, now }); let held = null, cmd = null, running = false; const phone = /^(?:iphone|ipad|android)$/.test(device), helper = () => !!(OS && !OS.phone), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const R = (text, x = {}) => ({ text, say: text, intent: 'call', src: 'ear', from: 'Your people book', links: [], private: true, ...x }), hold = (kind, d) => { held = { kind, at: now(), ...d }; }, ask = (text, kind, d) => { hold(kind, d); return R(text, { intent: 'call_ask', pending: { summary: text } }); };
  const far = async () => { try { const m = await remote(); return m.state().paired ? m : null; } catch (e) { return null; } };

  /* ---------------------------------------------------------------- who is meant */
  /** a number JARVIS was told once, in his memory on this device */
  function told(who) { for (const [k, f] of [['jarvis.memory.v1', 'items'], ['jarvis.assistant.v1', 'facts']]) try { const L = JSON.parse((storage || localStorage).getItem(k) || '{}')[f] || []; for (const x of L) { const t = String((x && x.text) || ''), m = /^(?:my )?(.{2,30}?)(?:'s|s')? (?:phone |cell |mobile )?number(?: is|:)?\s*(\+?\d[\d() .-]{8,}\d)/i.exec(clean(t)); if (m && alike(m[1], who.replace(/^my /i, '')) === 1 && number(m[2])) return number(m[2]); } } catch (e) { /* no memory here */ } return ''; }
  async function person(who) {
    const plain = who.replace(/^my /i, ''), n = number(who); if (n) return { sure: { id: '', name: shown(n), num: n, ways: { phone: { num: n } }, main: 'phone' }, exact: true };
    const f = B.find(plain); if (f.exact || THING.test(who)) return f; const t = told(plain); if (t) return { sure: B.set(cap(plain), 'phone', { num: t }), exact: true };
    if (OS && /^[\p{L}][\p{L}' -]{1,40}$/u.test(plain)) { const r = await Promise.race([Promise.resolve().then(() => OS.run('person', { who: cap(plain) })).catch(() => null), new Promise((ok) => setTimeout(ok, 6000, null))]), c = r && r.ok && r.contact, num = c && number(c.phone); if (num && [c.name, String(c.name).split(' ')[0]].some((x) => alike(plain, x) === 1)) return { sure: { id: '', name: c.name, num, ways: { phone: { num }, ...(c.email ? { teams: { mail: c.email } } : {}) }, main: 'phone' }, exact: true }; }
    return f;
  }
  const full = (p, id) => { const w = (p.ways || {})[id], ph = (p.ways || {}).phone; return !!w && !!(w.dm || w.user || w.num || w.link || w.mail || id === 'discord' && w.title && helper()) || /^(?:phone|messages|whatsapp|facetime|signal|telegram)$/.test(id) && !!(ph && ph.num); };
  const names = (L) => (L.length > 1 ? `${L.slice(0, -1).map((p) => p.name).join(', ')} or ${L[L.length - 1].name}` : L[0].name);

  /* ---------------------------------------------------------------- the call */
  /** c = { who, app, job: call | video | open | text, body, from, first } */
  async function go(c) {
    if (/phone/i.test(c.from || '') && !phone) return R('Say it on the phone itself, then it opens there.'); const f = await person(c.who), known = f.sure || (f.ask && !f.only);
    if (c.soft && !f.exact && !c.app) return null;                                          // "start a call with the roofer": his agency's card, not ours
    if (f.sure && f.exact) return reach(f.sure, c);
    if (known) { const L = f.sure ? [f.sure] : f.ask; hold('which', { L, c }); cmd = null; return L.length === 1 ? ask(`Do you mean ${L[0].name}?`, 'which', { L, c }) : R(`${names(L)}?`, { intent: 'call_ask', follow: L.map((p) => p.name) }); }
    if (!c.app && !GAMER.test(c.who) && !FAMILY.test(c.who) && (c.first || c.rare || THING.test(c.who) || c.who.split(' ').length > 3)) return null;
    const name = neat(cap(c.who.replace(/^my /i, ''))); if (c.app) return reach({ name, ways: {} }, c);
    hold('app', { name, c }); return R(`Where do you call ${name}: Discord, phone or WhatsApp?`, { intent: 'call_ask', follow: ['Discord', 'Phone', 'WhatsApp'] });
  }
  /** the address is missing: one question, and what he pastes next is it */
  function need(p, app, c) { B.wait({ name: p.name, app, job: c.job, body: c.body || '' }); hold('link', { name: p.name, app, c }); return R(WAYS[app].ask(p.name), { intent: 'call_ask', ...(app === 'discord' && phone && cmd && /call|video/.test(c.job || '') ? { follow: ['Call from my computer'] } : {}) }); }          // the screen shows the first sentence only: it has to be the thing he does
  async function reach(p, c) {
    let app = c.app || (c.face ? 'facetime' : ''); if (!app) { const L = Object.keys(p.ways || {}).filter((k) => full(p, k)); app = L.includes(p.main) ? p.main : L.includes('phone') ? 'phone' : L[0] || p.main || 'phone'; if (c.job === 'text' && app === 'phone') app = 'messages'; if (c.job === 'video' && app === 'phone') app = 'facetime'; }
    if (app === 'messages' && c.job !== 'text') app = 'phone'; if (app === 'facetime' && c.job === 'text') app = 'messages'; if (app === 'phone' && c.job === 'text') app = 'messages'; if (!WAYS[app]) return null;
    const wantFar = /mac|pc|computer|laptop/i.test(c.from || '') && phone, D = p.ways.discord || {}; cmd = { p, c: { ...c, app } }; if (p.id && full(p, app) && c.app && c.job !== 'text') B.main(p, app);
    if (app === 'discord' && (helper() || wantFar) && (c.job !== 'text' || !D.dm)) return D.dm || D.user || D.title ? discord(p, c, wantFar) : look(p.name, c, wantFar);
    if (app === 'discord' ? !D.dm : !full(p, app)) return need(p, app, c); const d = door(app, p, { job: c.job === 'open' ? 'text' : c.job, text: c.body, device }); if (!d) return R(app === 'facetime' ? `FaceTime rings only from an Apple device. ${number((p.ways.phone || {}).num) ? `Say: call ${p.name} on the phone.` : 'Say it on your iPhone or Mac.'}` : app === 'messages' ? 'Messages opens on your iPhone or Mac, not on this PC. Say it there, or say: on WhatsApp.' : 'That does not work on this device.');
    if (c.job !== 'text' && c.job !== 'open') B.called(p, app, c.job); if (d.auto) open(d.href);
    const apps = [{ href: d.href, label: d.label }]; if (/^discord:/.test(d.href)) apps.push({ href: d.href.replace('discord://-', 'https://discord.com'), label: 'In the browser' }); if (/^facetime-audio:/.test(d.href)) apps.push({ href: d.href.replace('facetime-audio', 'facetime'), label: 'With video' });
    const one = p.name.split(' '), whole = (s) => (one.length > 2 ? s.replace(one[0], () => p.name) : s), does = whole(d.label), tap = whole(d.tap), M = app === 'discord' && phone && c.job !== 'open' ? await far() : null, say = c.job === 'open' ? `${does}.` : c.job === 'text' ? `${does}, then ${tap}.${c.body ? ` Your words: "${c.body}"` : ''}` : d.auto ? `Calling ${p.name}${app === 'phone' ? '' : ` ${WAYS[app].say}`}. ${cap(tap)}.` : `${does}, then ${tap}.`;
    return R(say, { apps, intent: `call_${c.job}`, ...(d.copy ? { copy: d.copy } : {}), ...(M ? { follow: ['Call from my computer'] } : {}) });
  }

  /* ---------------------------------------------------------------- Discord on a computer: the helper there opens the chat and presses (core/tools_dial.py, steps.json) */
  async function hand(args, there) { const O = there ? await (await remote()).remote(12000).catch(() => null) : OS; if (!O) return { off: true }; let r = await O.run('discord_hands', args).catch(() => null); if (r && r.approval && r.ok === false) r = await O.post('approve', { id: r.approval, yes: true }).catch(() => null); return r || { off: true }; }          // the yes is the sentence he just said; a model that asks for this tool gets no such yes
  /** one thing at a time in Discord: the answer now, or a word now and the rest on a card. On Windows the page opens the link too: only the window he looks at may bring another one to the front, a helper behind it may not */
  async function work(args, there, name, then) {
    if (running) return R('I am still on the last one.'); if (device === 'win' && !there) open(args.url || 'discord://-/channels/@me'); running = true; const P = hand(args, there).finally(() => { running = false; }); let t; const quick = await Promise.race([P, new Promise((ok) => { t = setTimeout(ok, soon, null); })]); clearTimeout(t); if (quick) return then(quick);
    P.then((r) => { const x = then(r); try { tell({ key: `call-${now()}`, text: x.text, why: 'Your call.', ask: '' }); } catch (e) { /* no page */ } }); return R(`Discord is opening${there ? ' on your computer' : ''}. ${args.job === 'open' ? `I look for ${name}` : `I ring ${name} when the chat is there`}.`);
  }
  const SEEK = /^[\w.# -]{2,40}$/, seek = (...L) => L.map((x) => String(x || '').replace(/#\d+$/, '').trim()).find((x) => SEEK.test(x)) || '';
  /** somebody new, and no link: Discord's own search opens the chat, he looks at it and says whether that is the one. Only then it is kept, and only then it rings */
  async function look(name, c, there) {
    if (!seek(name)) return need({ name, ways: {} }, 'discord', c); return work({ job: 'open', url: '', find: seek(name), expect: [name], name }, there, name, (r) => {
      if (!r || r.off || !r.state && !/^(?:who|search)$/.test(r.why)) return result(r, { name, ways: {} }, c, there, 'open'); const title = r.why === 'search' || /^(?:friends|message requests|nitro|shop|quests|discover)$/i.test(r.title || '') ? '' : r.title || ''; if (!title) return need({ name, ways: {} }, 'discord', c);
      return ask(alike(title, name) === 1 ? `Is the open Discord chat the right ${title}? ${/call|video/.test(c.job) ? 'Say yes and I call.' : 'Say yes and I keep it.'}` : `Is ${title} the same person as ${name}? That chat opened, so I rang nobody.`, 'found', { name, title, c, there });
    });
  }
  async function discord(p, c, there, more = {}) {
    const w = p.ways.discord || {}; if (/call|video/.test(c.job) && B.opt('press') === undefined) return ask(`Shall I press Discord's call button for you, although its rules warn about automated accounts? It is your own app and one call at a time. Discord does not say whether that is allowed, so it is your choice. No means I only open the chat.`, 'press', { p, c, there });
    const job = B.opt('press') === false && /call|video/.test(c.job) || c.job === 'text' ? 'open' : c.job, key = (B.opt('keys') || {})[there ? 'far' : device];
    const args = { job, url: w.dm ? `discord://-/channels/@me/${w.dm}` : '', find: w.dm ? '' : seek(w.user, w.title, p.name), expect: (w.dm ? [w.title, w.user, p.name] : [w.title]).filter(Boolean), name: p.name, ...(key ? { key } : {}), ...more };
    return work(args, there, p.name, (r) => result(r, p, c, there, job));
  }
  function result(r, p, c, there, job) {
    const x = { intent: 'call_discord', from: there ? 'Your computer' : 'This computer' }, d = p.ways.discord || {}, web = d.dm ? [{ href: `https://discord.com/channels/@me/${d.dm}`, label: `Open ${p.name} in Discord` }] : [];
    if (!r || r.off) return R(there ? 'Your computer is not answering. Is it on, with Olympus open?' : 'The helper on this computer does not answer.', { ...x, apps: web }); if (/There is no tool called/.test(r.say || '')) return R('The Olympus on that computer is older than this page. Paste its one line there again, then I can. Until then, open the chat and press the phone.', { ...x, apps: web });
    if (r.state) { if (c.job !== 'text') B.called(p, 'discord', c.job); if (r.title && p.id && !d.title) B.title(p, r.title); if (c.job === 'text') return R(`The chat with ${p.name} is open, paste your words and press send.`, { ...x, ...(c.body ? { copy: c.body } : {}) }); return R(job === 'open' && c.job !== 'open' ? `The chat with ${p.name} is open. Press the phone at the top.` : r.say, x); }
    if (r.why === 'search' && !d.dm) return need(p, 'discord', c); if (r.why === 'who') { if (d.dm || r.title) return ask(r.title ? `Is ${r.title} the same person as ${p.name}? That chat opened, so I rang nobody.` : `Is the chat that is open in Discord the one with ${p.name}? Discord does not say, so I rang nobody.`, 'right', { p, c, there, title: r.title || '' }); }
    return R(r.say || 'Discord did not do that. Nobody was rung.', { ...x, ...(r.why === 'app' ? { apps: web } : {}) });
  }

  /* ---------------------------------------------------------------- what he teaches */
  function keep(name, app, x) {
    const a = address(app, x), id = app === 'messages' ? 'phone' : app; if (!a) return app === 'discord' ? R('That is not a Discord name or the link of a chat. Hold a message in your chat with them, tap Copy Message Link, and paste it here.') : R(`I cannot use that for ${WAYS[app].name}. ${WAYS[app].ask(name)}`);
    if (a.server) return R('That link is from a server, not from your chat with one person. Open the chat with them, hold a message there and tap Copy Message Link.'); if (a.dm) { const o = B.people().find((p) => (p.ways.discord || {}).dm === a.dm && alike(p.name, name) < 1); if (o) return R(`That link is your chat with ${o.name}, so I left ${name} as it was. If ${o.name} is the same person, say: when I say ${name}, I mean ${o.name}.`); }
    const was = B.same(name) || (B.find(name).exact ? B.find(name).sure : null), p = B.set(was ? was.name : name, id, { ...a, ...(a.dm ? { title: '' } : {}) }); B.wait(null); if (id === 'phone' && OS) Promise.resolve().then(() => OS.run('person_add', { who: p.name, phone: a.num })).catch(() => {}); return p;
  }
  function saved(p, app, c) { const text = `${p.name} is saved ${WAYS[app].say}.`; if (!c || !/call|video/.test(c.job)) return R(`${text} Say: call ${p.name}.`); return ask(`Call ${p.name} now? ${text}`, 'now', { p, c: { ...c, app } }); }
  function teach(t) {
    let m; const s = t.replace(/^(?:remember|save|note|add|store)(?: that)?[:, ]+/i, ''), ok = (w) => w && !/^(?:message|text|msg|dm|tell|write|send|ping|call|ring|phone|dial|video|open|hit up)\b/i.test(w) && !NOBODY.test(w) && !LATER.test(w) && !/^(?:is|are|was|do|does|did|can|everything|nothing|there|all)\b/i.test(w), nice = (w) => cap(w.replace(/^my /i, '').trim());
    for (const r of [TEACH.as, TEACH.onis, TEACH.at]) if ((m = r.exec(s)) && ok(m.groups.who) && appOf(m.groups.app)) { const app = appOf(m.groups.app), x = m.groups.x; if (!address(app, x) && !/https?:|@|\d/.test(x)) continue; const p = keep(nice(m.groups.who), app, x); return p.ways ? saved(p, app, null) : p; }
    if ((m = TEACH.num.exec(s)) && ok(m.groups.who) && number(m.groups.x)) { const p = keep(nice(m.groups.who), 'phone', m.groups.x); return p.ways ? R(`${p.name}: ${shown(number(m.groups.x))}. Say: call ${p.name}.`) : p; }
    if ((m = TEACH.on.exec(s)) && ok(m.groups.who) && !/^(?:the|he|she|they|we)\b/i.test(m.groups.who)) { const app = appOf(m.groups.app), n = nice(m.groups.who), p = B.find(n).exact ? B.find(n).sure : { name: n, ways: {} }; if (full(p, app)) { B.main(p, app); return R(`${p.name} ${WAYS[app].say}, noted.`); } if (app === 'discord' && helper()) return look(p.name, { who: p.name, app, job: '' }, false); return need(p, app, { job: '' }); }
    for (const r of TEACH.nick) if ((m = r.exec(s))) { const f = B.find(m.groups.a); if (!f.exact) { if (/^nick|^another|^short/i.test(s)) return R(`I do not have ${m.groups.a} yet.`); continue; } const o = B.find(m.groups.b); if (o.exact && o.sure.id !== f.sure.id) return R(`${m.groups.b} is already ${o.sure.name}. Pick another word.`); B.nick(f.sure, m.groups.b); return R(`${cap(m.groups.b)} is ${f.sure.name}.`); }
    if ((m = TEACH.drop.exec(s))) { const f = B.find(m.groups.who); if (!f.exact) return R(`${cap(m.groups.who)} is not in your call list.`); B.drop(f.sure); return R(`${f.sure.name} is out of your call list.`); } return null;
  }

  /* ---------------------------------------------------------------- an open question */
  async function answer(t) {
    const h = held; if (!h || now() - h.at > (h.kind === 'link' ? LINKS : YESNO)) { held = null; return undefined; } const yes = YES.test(t), no = NO.test(t);
    if (no) { held = null; if (h.kind === 'press') { B.opt('press', false); return discord(h.p, h.c, h.there); } if (h.kind === 'link') B.wait(null); if (h.kind === 'found') return need({ name: h.name, ways: {} }, 'discord', h.c); if (h.kind === 'right' && h.p.id) return R(`OK, nobody was rung. Paste the link of your chat with ${h.p.name} and I keep the right one.`); return R('OK. Nobody was rung.'); }
    if (h.kind === 'press' && yes) { held = null; B.opt('press', true); return discord(h.p, h.c, h.there); } if (h.kind === 'now' && yes) { held = null; return reach(B.get(h.p.id) || h.p, h.c); }
    if (h.kind === 'right' && yes) { held = null; if (h.title && h.p.id) B.title(h.p, h.title); const p = B.get(h.p.id) || h.p; return discord(h.title ? { ...p, ways: { ...p.ways, discord: { ...p.ways.discord, title: h.title } } } : p, h.c, h.there, h.title ? {} : { anyway: true }); }
    if (h.kind === 'found' && yes) { held = null; B.wait(null); const eq = alike(h.title, h.name) === 1, p = B.set(B.same(h.name) ? h.name : eq ? h.title : h.name, 'discord', { title: h.title }); if (eq && p.name !== h.name) B.heard(p, h.name); if (h.c.job === 'text') return result({ ok: true, state: 'open', title: h.title }, p, h.c, h.there, 'open'); return /call|video/.test(h.c.job) ? discord(B.get(p.id) || p, h.c, h.there) : saved(p, 'discord', null); }
    if (h.kind === 'name' && yes) { held = null; const p = keep(h.name, h.app, h.x); return p.ways ? saved(p, h.app, h.c) : p; }
    if (h.kind === 'which') { const i = /\b(?:first|1st|former)\b|^(?:one|1)$/i.test(t) ? 0 : /\b(?:second|2nd|latter|other)\b|^(?:two|2)$/i.test(t) ? 1 : h.L.findIndex((p) => alike(t.replace(/^(?:i mean|the|no,?) /i, ''), p.name) === 1), p = h.L.length === 1 && yes ? h.L[0] : h.L[i]; if (p) { held = null; B.heard(p, h.c.who); return reach(B.get(p.id) || p, h.c); } }
    if (h.kind === 'app') { const app = appOf(t.replace(/^(?:on|it'?s|via|over|in|by) /i, '')), n = number(t); if (n) { const p = keep(h.name, 'phone', t); held = null; return saved(p, 'phone', h.c); } if (app) { held = null; return reach({ name: h.name, ways: {} }, { ...h.c, app }); } }
    if (h.kind === 'link') {
      const x = t.replace(/^(?:here(?: it is)?|it'?s|it is|the (?:link|name|number) is|(?:their|his|her) (?:name|number|handle) is|name)[:, ]+/i, '').trim(), a = !/\s/.test(x) || number(x) ? address(h.app, x) : null, sayso = x !== t;
      if (a && (a.server || a.dm || a.num || a.link || a.mail || /[@\d_.]|https?:/.test(x))) { const p = keep(h.name, h.app, x); if (!p.ways) return p; held = null; return saved(p, h.app, h.c); }
      if (a && a.user && !SOFT.test(x) && (sayso || x.length > 2)) return ask(`${h.name}'s ${WAYS[h.app].name} name is ${x}, right?`, 'name', { name: h.name, app: h.app, x, c: h.c });
    }
    if (h.kind === 'whose' && t.split(' ').length < 6 && !/https?:/.test(t) && !LATER.test(t)) { const n = cap(t.replace(/^(?:it'?s|that'?s|with|my)\s+/i, '').replace(/^(?:my|with) /i, '')); if (n && !NOBODY.test(n) && !SOFT.test(n)) { held = null; const p = keep(n, 'discord', h.x); return p.ways ? saved(p, 'discord', null) : p; } }
    return undefined;
  }

  /* ---------------------------------------------------------------- one sentence */
  async function hear(text, op = {}) {
    if (op.exact || op.images && op.images.length) return null; const raw = clean(text); if (!raw || raw.length > 600) return null; const t = bare(raw), a = held || B.wait() ? await pending(raw.replace(/[ !?]+$/, ''), t) : undefined; if (a !== undefined) return a;
    const link = /(?:https?|discord):\/\/\S+/.exec(raw), id = link && discordId(link[0]); let m;
    if (id) { const n = raw.replace(link[0], '').replace(/\b(?:on|in) discord\b|\b(?:is|this is|that'?s|that is|link|chat|with|for|the|my|save)\b|[:=,'-]/gi, ' ').replace(/\s+/g, ' ').trim(); if (id.server && n) return null; if (id.server) return keep('them', 'discord', link[0]); if (n && n.length < 40) { const p = keep(cap(n), 'discord', link[0]); return p.ways ? saved(p, 'discord', null) : p; } hold('whose', { x: link[0] }); return R('Whose chat is that?', { intent: 'call_ask' }); }
    if (link && !TEACH.at.test(raw) && !TEACH.onis.test(raw)) return null; const k = teach(t) || (link ? teach(raw) : null); if (k) return k;
    const L = B.last(), ago = L ? now() - L.at : Infinity;
    if (FARS.test(t) && cmd) return reach(cmd.p, { ...cmd.c, from: 'computer' });
    if (LAST.test(t) || AGAIN.test(t) && ago < 180000 && cmd) { if (!L) return LAST.test(t) ? R('I have not called anybody for you yet. Say: call, and the name.') : null; const p = B.get(L.id) || (L.num ? { id: '', name: L.name, num: L.num, ways: { phone: { num: L.num } }, main: 'phone' } : null); return p ? reach(p, { who: p.name, app: L.way, job: L.job || 'call' }) : go({ who: L.name, app: L.way, job: L.job || 'call' }); }
    if (HANG.test(t) || END.test(t) && ago < 14400000) { if (helper()) return aside('hangup', HANG.test(t)); return R(phone ? `Press the red button${L && ago < 14400000 && L.way !== 'phone' ? ` in ${WAYS[L.way].name}` : ''}. A page cannot end a call.` : 'Press the red phone in the app. Only the Olympus helper on this computer can press it for you.'); }
    if (helper()) { const j = MUTE.test(t) ? 'mute' : DEAF.test(t) ? 'deafen' : DECLINE.test(t) ? 'decline' : ANSWER.test(t) && /discord|call/i.test(t) ? 'answer' : ''; if (j) return aside(j); }
    if (WHOM.test(t)) return list(); if (PRESS.test(t) || NOPRESS.test(t)) { const on = PRESS.test(t); B.opt('press', on); return R(on ? 'I press the call button in Discord when you name somebody.' : 'I only open the chat. You press the phone.'); }
    if (OTHERKEY.test(t)) { const O = ORDER[device === 'win' ? 'win' : 'mac'], K = B.opt('keys') || {}, n = O[(O.indexOf(K[device] || O[0]) + 1) % O.length]; B.opt('keys', { ...K, [device]: n, far: n }); return R(`I press ${n.replace('ctrl', 'Control').replace('cmd', 'Command').replace('+', ' and ')} from now on. Discord lists its own key under Control and slash.`); }
    if ((m = NEW.exec(t))) { const w = WAYS[appOf(m.groups.app)]; return R(`${w.name} opens a new room. Tap, ${w.fresh.tap}.`, { apps: [w.fresh] }); }
    for (const [r, job] of CALLS) if ((m = r.exec(t))) {
      const g = m.groups, app = appOf(g.app || g.app1 || ''), who = g.who.trim().replace(/[,.]+$/, ''); if (!who) continue; const hit = B.find(who.replace(/^my /i, '')).exact; if (!hit && !number(who) && (NOBODY.test(who) || LATER.test(who) || who.split(' ').length > 5)) return null; if (job === 'face' && app === 'discord' && !hit) continue;
      return go({ who, app, job: job === 'face' ? (app === 'facetime' ? 'video' : 'call') : job === 'start' ? (g.vid ? 'video' : 'call') : job === 'ring' ? 'call' : job, from: g.from || '', first: !!op.first, soft: job === 'start', rare: job !== 'call' });
    }
    return write(t, raw, op);
  }
  async function pending(raw, t) { if (!held) { const w = B.wait(); if (w && WAYS[w.app]) held = { kind: 'link', at: now(), name: w.name, app: w.app, c: { who: w.name, app: w.app, job: w.job, body: w.body } }; } const a = await answer(/https?:|@/.test(raw) ? raw : t); return a; }          // the page was closed while he fetched the link
  /** "text Nova on Discord: gg", "text mom I'm late" (only somebody from his book; everybody else has core/tools_quick.py) */
  function write(t, raw, op) {
    let m; const body = (s) => cap(String(s || '').trim().replace(/^"|"$/g, '')), end = raw.replace(LEAD, '').trim();
    for (const r of WRITE) if ((m = r.exec(end)) || (m = r.exec(t))) { const g = m.groups, app = appOf(g.app || g.app1 || ''), who = g.who.trim(); if (NOBODY.test(who) || !app && !B.find(who).exact) continue; return go({ who, app, job: 'text', body: body(g.body), first: !!op.first }); }
    if ((m = WRITE2.exec(end))) { const W = m.groups.rest.split(' '), app = /^whats/i.test(m.groups.verb) ? 'whatsapp' : /^tele/i.test(m.groups.verb) ? 'telegram' : ''; for (let n = Math.min(4, W.length); n > 0; n--) { const who = W.slice(0, n).join(' ').replace(/[,:]$/, ''), f = B.find(who.replace(/^my /i, '')); if (f.exact) return go({ who, app, job: 'text', body: body(W.slice(n).join(' ').replace(/^(?:that|saying(?: that)?)\s+/i, '')) }); } } return null;
  }
  async function aside(job, sure = true) { if (running) return R('I am still on the last one.'); running = true; const r = await hand({ job, url: '', find: '', expect: [], name: '' }).finally(() => { running = false; }); if (!r || r.off || /There is no tool called/.test(r.say || '')) return R('The helper on this computer cannot do that yet. Press it in Discord.'); if (r.why === 'nobutton' && job === 'hangup') return sure ? R('I see no call in Discord on this computer.') : null; return R(r.say || 'Done.', { from: 'This computer' }); }
  function list() { const P = B.people(); if (!P.length) return R('Nobody yet. Say for example: D1 FPC3 is on Discord. Then I ask for the link once.'); return R(P.slice(0, 20).map((p) => `${p.name}: ${Object.keys(p.ways).map((k) => WAYS[k] && WAYS[k].name).filter(Boolean).join(', ') || 'no address yet'}${(p.nick || []).length ? ` (also ${p.nick.join(', ')})` : ''}`).join('\n'), { say: `${P.length} ${P.length === 1 ? 'person' : 'people'} in your call list.` }); }
  /** somebody else answered in between: a yes after that is not about a call any more */
  function note(text, r) { if (!r || r.team === 'calls' || /^call/.test(r.intent || '')) return; if (held && held.kind !== 'link') held = null; cmd = null; }

  /* ---------------------------------------------------------------- for an AI (jarvis/hands.js): a wish, never a yes */
  function tools() {
    const apps = Object.keys(WAYS).join(', '), who = 'the name exactly as he said it', app = `optional: the app he named, one of ${apps}`, pick = (a) => appOf(a) || (WAYS[a] ? a : ''), fine = (n) => { n = bare(n); return n && n.length < 50 && !NOBODY.test(n) && !/https?:|[\n<>]/.test(n) ? n : ''; }, on = (a) => (pick(a.app) ? ` ${WAYS[pick(a.app)].say}` : '');
    /** a question of ours goes through the one yes of hands.js */
    const out = (r) => (!r ? R('I could not read who that is. Say: call, and the name.') : r.pending && held ? { ...r, pending: { text: r.text, commit: async () => out(await answer('yes')), cancel: async () => answer('no') } } : r), run = (a, job, body) => { const n = typeof a.who === 'string' ? fine(a.who) : ''; return n ? go({ who: n, app: pick(a.app), job, body }).then(out) : out(null); }, yes = (v) => v === true || /^(?:yes|true|1)$/i.test(String(v || ''));
    return [
      { name: 'call_person', does: 'Call one person on Discord, phone, FaceTime, WhatsApp, Telegram and others. Only when he himself asks for this call now.', args: { who, app, video: 'optional: yes or no: a video call' }, ask: 'first', private: true, hear: /\b(?:call|ring|dial|phone|buzz|face ?time)\b/i, check: ['who', 'app'], step: 'Calling', ms: 95000, will: (a) => `${yes(a.video) ? 'Video call' : 'Call'} ${clean(a.who)}${on(a)}`, run: async (a = {}) => run(a, yes(a.video) ? 'video' : 'call') },
      { name: 'message_person', does: 'Open a chat with one person with his words ready in it. He presses send himself.', args: { who, app, text: 'the words for that person' }, ask: 'first', private: true, hear: /\b(?:text|message|msg|dm|write|tell|ping)\b/i, check: ['who', 'app'], step: 'Opening the chat', will: (a) => `Open the chat with ${clean(a.who)}${on(a)} with these words ready: "${clean(a.text).slice(0, 500)}"`, run: async (a = {}) => run(a, 'text', clean(a.text).slice(0, 500)) },
      { name: 'people_list', does: 'Who he can call, and on which apps', args: {}, reads: true, ask: 'never', private: true, hear: /\bwho can (?:i|you) call\b|\b(?:call list|people book|phone ?book)\b/i, step: 'Looking', run: async () => list() },
    ];
  }
  return { hear, note, tools, book: B, waits: () => !!(held || B.wait()) };
}
