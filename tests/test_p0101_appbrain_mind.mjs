/* JARVIS in the Claude app, the mind (2027-01-01): tools/jarvis_deep/mind/** in node with a pretend Claude. No network, no real Claude.
 *   node tests/test_p0101_appbrain_mind.mjs        (~3 s) */
import { mount } from './_appbrain_mount.mjs';
const load = mount(), { route, alike } = await load('mind/route.js'), P = await load('mind/polish.js'), { sheet } = await load('mind/character.js'), { createCore } = await load('mind/core.js'), { createThread } = await load('mind/thread.js'), { createKnown } = await load('mind/memory.js'), F = await load('mind/first.js'), O = await load('mind/order.js'), { createDesk } = await load('desk.js');
let n = 0, bad = 0; const ok = (name, c, got) => { n++; if (!c) { bad++; console.log('FAIL', name, got === undefined ? '' : JSON.stringify(got).slice(0, 700)); } };

/* ---------------- 1. what kind of question: [sentence, lane, web?] */
const KINDS = `how are you|talk
tell me a joke|talk
i feel like crap today|talk
what's 17% of 2340|talk
12*19|talk
write me a text to my landlord about the heater|talk
translate good night to italian|talk
fix this python code for me|talk
what do you think of me|talk
who won the super bowl|world
what is a black hole|world
who is the ceo of nvidia|world
how much does a tesla cost|world
is creatine safe|world
best pizza in new york|world
should i learn python or javascript|talk world
why is my dog licking his paws|world
my back hurts what do i do|world
why|talk
should i turn trading back on|own
what's the most useful dashboard i never look at|own
how do i make an excel dashboard|world own
i got rejected by a girl today|talk
my dog died this morning|talk
what did we talk about so far|talk
sum up this talk|talk
i was fired today can they just do that|world talk
what did we test on vwap|own
why do cats purr|world
why is the sky dark at night|world
no way he won again|world
how far is mercury from the sun|world
how tall is mount olympus|world
how's mercury doing this month|own
do i have any open bills|own
what do i have to do to open an llc|world
i feel like i'm losing my accounts|own
can i deduct my car|world
how do i sleep better|world
how do i price a website for a client|world
which of my clients owes me money|own
should i buy a house or rent|world
i'm so tired today man|talk
i think the lakers will win tonight|world
how do i ask my boss for a raise|world
how do i build a website|world
how do i write a good email to a client|world
what's the weather tomorrow|world
how much room does atlas have|own
how close am i to the first payout|own
what should i do today|own
brief me|own
what changed since yesterday|own
which of my accounts is closest to passing|own
did we test the vwap idea|own
how is my agency doing|own
what does my kalshi bot say|own
how much money have i spent|own
what does the fed meeting mean for my accounts|own
read my email|mail
did anyone email me about the invoice|mail
what's on my calendar tomorrow|mail
am i free friday|mail
write a cold email to a dentist|talk world
add a weather panel to the war room|order
add a feature that counts my pushups|order
can you build a page that shows my payouts|order
fix the button on the kalshi page|order
change your voice to something deeper|order
make jarvis faster|order
make me a workout plan|world talk
build me a landing page for a dentist|world talk
create a poem about rain|world talk
add 5 and 7|world talk`.split('\n').map((l) => l.split('|'));
for (const [q, want] of KINDS) { const r = route(q, {}); ok(`1. "${q}" -> ${want}`, want.split(' ').includes(r.lane), r); }
ok('1. "how close am i to my payout today" is his data, and the web is there if it is needed', route('how close am i to my payout today', {}).web === true);
ok('1. a follow-up stays with his things', route('and what about the other one', { last: { lane: 'own' } }).lane === 'own' && route('why', { last: { lane: 'own' } }).lane === 'own' && route('who is the president of france', { last: { lane: 'own' } }).lane === 'world');
ok('1. alike', alike('who is the ceo of nvidia', "who's the nvidia ceo") > 0.6 && alike('who is the ceo of nvidia', 'who is the ceo of apple') < 0.6);

/* ---------------- 2. house style */
ok('2. filler goes, the answer stays', P.clean('Great question! The sky is blue.') === 'The sky is blue.' && P.clean("Certainly, sir. Here's a quick breakdown: Paris.") === 'Paris.' && P.clean('Sure thing. I did.') === 'I did.', [P.clean('Great question! The sky is blue.'), P.clean("Certainly, sir. Here's a quick breakdown: Paris.")]);
ok('2. no em dash, no shouting, no emoji; ranges and code stay', P.clean('It is big \u2014 very big! \u{1F680} From 10\u201320 to `a \u2014 b!`') === 'It is big, very big. From 10-20 to `a \u2014 b!`', P.clean('It is big \u2014 very big! \u{1F680} From 10\u201320 to `a \u2014 b!`'));
ok('2. "let me know" at the end goes; 5! in a sum stays', P.clean('Boil them nine minutes, then into ice water so they peel. Let me know if you want more!') === 'Boil them nine minutes, then into ice water so they peel.' && P.clean('5! = 120') === '5! = 120', P.clean('5! = 120'));
const T = P.split('Paris.\n\n@@next: how old is it | who built it\n@@note: His sister lives in Lyon\n@@show: {"kind":"bars","title":"Height","unit":"","items":[["A",1],["B",2]]}');
ok('2. the last lines are read and taken out', T.body.trim() === 'Paris.' && T.next.length === 2 && T.note === 'His sister lives in Lyon' && T.show.kind === 'bars' && T.show.data.items.length === 2, T);
ok('2. @@look and @@desk alone', P.split('@@look: fed meeting january 2027').look === 'fed meeting january 2027' && P.split('@@desk').desk && !P.split('@@desk').body.trim());
const whole = 'Great question! Paris has been the capital since 987.\n@@next: a thing | another', shown = []; for (let i = 1; i <= whole.length; i++) { const s = P.stream(whole.slice(0, i)); if (s) shown.push(s); }
ok('2. while words come: never filler, never a @@ line, only growing', shown.length > 10 && !shown.some((s) => /Great|@|next/.test(s)) && shown.every((s, i) => !i || s.startsWith(shown[i - 1].replace(/[.\s]$/, '').slice(0, -2))) && shown[shown.length - 1] === 'Paris has been the capital since 987.', shown.slice(0, 4));
ok('2. a broken picture is no picture', P.split('x\n@@show: {"kind":"bars"').show === null && P.picture({ kind: 'bars', title: 'x', items: [['a', 'b']] }) === null);
ok('2. for the ear: no marks, a long one by its heart', !/[*|#`]/.test(P.sayable('### A\n- **b** 5%\n| x | y |')) && P.sayable('up 5%') === 'up 5 percent.' && P.spoken('One two three four five six seven eight nine ten. '.repeat(20)).length < 420);

ok('2. a number with a point does not end the first sentence', P.opening('About $3.3 billion, going by Forbes. The rest is talk.') === 'About $3.3 billion, going by Forbes.', P.opening('About $3.3 billion, going by Forbes. The rest is talk.'));

/* ---------------- 3. a pretend Claude */
function claude(script, lim) {
  const calls = []; let i = 0;
  const go = async (input, op, json) => {
    const c = { input, op, all: JSON.stringify(input), results: [] }; calls.push(c); if (op.webSearch && op.tools) throw { code: 'invalid_request' };
    const s = typeof script === 'function' ? await script(c, calls.length) : script[Math.min(i++, script.length - 1)]; if (s.fail) throw { code: s.fail, text: s.partial };
    for (const [name, x] of s.tools || []) { const t = (op.tools || []).find((y) => y.name === name); if (s.pre && op.onText) op.onText({ text: s.pre, delta: s.pre }); c.results.push(t ? await t.execute(x, {}).catch((e) => 'Error: ' + e.message) : 'NOT OFFERED'); }
    const text = (s.pre ? s.pre + '\n\n' : '') + s.text; if (json) return s.json; if (op.onText) for (let k = 7; ; k += 7) { op.onText({ text: text.slice(0, k), delta: '' }); if (k >= text.length) break; } return { text, truncated: !!s.truncated, modelTierApplied: op.modelTier || 'default', ...(op.webSearch ? { sources: s.sources || [] } : {}) };
  };
  const f = (a, b) => go(a, b || {}, false); f.json = (a, b) => go(a, b || {}, true); f.limits = async () => ({ modelTiers: ['default', 'complex', 'quick'], tools: { maxCount: 16 }, webSearch: { maxSearches: 5 }, images: { maxCount: 5 }, ...lim }); f.calls = calls; return f;
}
const NOW = Date.parse('2027-01-01T18:00:00Z'), FILE = { accounts: [{ key: 'atlas', name: 'ATLAS', room: 546.04, balance: 429 }, { key: 'zlarior', name: 'Zlarior', room: 1158.9, balance: 51238 }] };
const desk = createDesk({ index: { t: NOW / 1000 - 7200, files: { 'board/board.json': { src: 'x', t: NOW / 1000 - 7200 } }, dashboards: [{ id: 'mffu', room: 'trading', t: 'MFFU center', d: 'Every prop account', url: 'https://x.test/m', files: ['board/board.json'] }] }, get: async () => FILE, find: async () => [], know: () => [], now: () => NOW });
const fakeDb = () => { const D = {}; return { D, doc: (p) => ({ get: async () => ({ exists: p in D, data: () => D[p] }), set: async (v) => { D[p] = JSON.parse(JSON.stringify(v)); }, delete: async () => { delete D[p]; } }), collection: (p) => ({ get: async () => ({ docs: Object.keys(D).filter((k) => k.startsWith(p + '/')).map((k) => ({ id: k.split('/').pop(), exists: true, data: () => D[k] })) }), add: async (v) => { const id = 'n' + Object.keys(D).length + Math.random().toString(36).slice(2, 6); D[p + '/' + id] = v; return { id }; }, doc: (id) => ({ delete: async () => { delete D[p + '/' + id]; } }) }) }; };
async function mind(script, x) {
  x = x || {}; const s = claude(script, x.lim), thread = createThread({ now: () => NOW }), db = fakeDb(), known = createKnown({ db, uid: 'u1', now: () => NOW }); for (const t of x.knows || []) await known.add(t);
  const core = createCore({ sample: s, desk, thread, memory: known, records: async () => 'Account ATLAS (funded): profit $429, drawdown room $546.', ready: async () => '', age: () => '2 hours ago', now: () => NOW, tz: 'America/New_York', hands: () => x.hands || null, confirm: x.confirm, nestMs: x.nestMs || 300, web: x.web, webLink: x.webLink });
  const words = [], steps = []; return { s, core, thread, known, words, steps, ask: (q, op) => core.ask(q, { onWords: (t) => words.push(t), onStep: (t) => steps.push(t.text), ...(op || {}) }) };
}
const SRC = [{ url: 'https://fed.test/a', title: 'Fed' }, { url: 'javascript:alert(1)', title: 'bad' }, { url: 'http://plain.test', title: 'old' }];

/* a world question: one call, with the web, words at once, nothing of his in it */
let m = await mind([{ text: 'Jensen Huang runs Nvidia, since 1993.\n@@next: what is he worth | how did he start', sources: SRC }], { knows: ['I live in Springfield', 'My sister Ana is a nurse'] }), r = await m.ask('who is the ceo of nvidia');
ok('3. world: ONE call, web on, no tools; sources only https; two follow-ups; from the web', m.s.calls.length === 1 && m.s.calls[0].op.webSearch === true && !m.s.calls[0].op.tools && r.text === 'Jensen Huang runs Nvidia, since 1993.' && r.sources.length === 1 && r.follow.length === 2 && r.from === 'Web', r);
ok('3. world: nothing he told him and no record is in that call', !/Springfield|Ana|ATLAS|\$429/.test(m.s.calls[0].all));
ok('3. world: the words grow on the screen and never show the @@ lines', m.words.length > 2 && !m.words.some((w) => /@@|next:/.test(w)) && m.words[m.words.length - 1] === r.text, m.words.slice(-2));
r = await m.ask('how old is he'); ok('3. a follow-up carries the talk', /Jensen Huang/.test(m.s.calls[1].all) && m.s.calls[1].op.webSearch);
r = await m.ask('who is the ceo of nvidia'); ok('3. asked again: he is told what he said, and his last openings', /HE ASKED THIS BEFORE/.test(m.s.calls[2].all) && /YOUR LAST OPENINGS/.test(m.s.calls[2].all));

/* small talk: one call, no web; Claude may ask to look */
m = await mind([{ text: 'Awake, unlike the market. You?' }]); r = await m.ask('how are you'); ok('3. small talk: one call, no web, no tools, never the smallest model', m.s.calls.length === 1 && !m.s.calls[0].op.webSearch && !m.s.calls[0].op.tools && m.s.calls[0].op.modelTier === undefined && r.from === 'Claude', r);
m = await mind((c) => (c.op.webSearch ? { text: 'It came out in June.', sources: SRC } : { text: '@@look: release date of the game' })); r = await m.ask('tell me about that new game everyone plays, as a poem'); ok('3. @@look: the page looks it up and he only sees the answer', r.text === 'It came out in June.' && m.s.calls.length === 2 && !m.words.some((w) => /@@/.test(w)), [r.text, m.s.calls.length]);
m = await mind((c) => (c.op.tools ? { text: 'You have $546 of room there.' } : { text: '@@desk' })); r = await m.ask('how am i doing compared to last month with the firm stuff'); ok('3. @@desk: asked again with his data', r.text === 'You have $546 of room there.' && m.s.calls.length <= 2, [r.text, m.s.calls.length]);

/* his own things */
m = await mind([{ pre: 'Let me check.', tools: [['read_dashboard', { dashboard: 'mffu' }]], text: 'ATLAS has $546.04 left before the floor. Zlarior has $1,158.90.' }]); r = await m.ask('how much room does atlas have');
ok('4. own: tools, no web flag; the talk before a tool is not in the answer', m.s.calls[0].op.tools && !m.s.calls[0].op.webSearch && r.text.startsWith('ATLAS has $546.04') && !m.words.some((w) => /Let me/.test(w)) && r.sources[0].title === 'MFFU center' && r.links[0].href === 'https://x.test/m' && r.from === 'Your data', [r, m.words.slice(0, 2)]);
m = await mind([{ text: 'You will make $9,999 on ATLAS this month. Stocks return about 7% a year over the long run.' }, { text: 'You will make $9,999 on ATLAS this month. Stocks return about 7% a year over the long run.' }]); r = await m.ask('what will my account make this month');
ok('4. a number about HIM from nowhere is asked again once, then left out; a number about the world stays', !/9,999/.test(r.text) && /7%/.test(r.text) && r.dropped === 1 && m.s.calls.length === 2 && !m.words.join().includes('9,999'), r.text);
m = await mind([{ text: 'Your room is thin. Now arm ATLAS and buy 2 MNQ long.' }]); r = await m.ask('how is atlas doing'); ok('4. never arm or order, whatever Claude writes', !/arm ATLAS|buy 2/.test(r.text + m.words.join()), r.text);

/* the web inside his data: a call inside a call, and what happens when the app does not run one */
m = await mind((c) => (c.op.webSearch ? { text: 'The Fed meets January 27.', sources: SRC } : { tools: [['ask_web', { question: 'next Fed meeting date' }]], text: 'The Fed meets January 27. You have $546 of room, so keep quiet that day.' })); r = await m.ask('what does the next fed meeting mean for my accounts');
const W = m.s.calls.find((c) => c.op.webSearch); ok('5. his data and the web in ONE answer: the web call holds nothing of his', r.text.startsWith('The Fed meets') && r.sources.some((s) => s.url === 'https://fed.test/a') && W && typeof W.input === 'string' && !/ATLAS|\$|my accounts/.test(W.input), [r.text, W && W.input]);
m = await mind((c, k) => (c.op.webSearch ? (c.op.signal && k < 4 ? new Promise((_, no) => c.op.signal.addEventListener('abort', () => no({ code: 'cancelled' }))) : { text: 'The Fed meets January 27.', sources: SRC }) : /WHAT THE WEB SAID/.test(c.all) ? { text: 'January 27, and you have $546 of room.' } : { tools: [['ask_web', { question: 'next Fed meeting date' }]], text: '@@look: next Fed meeting date' }), { nestMs: 60 }); r = await m.ask('what does the next fed meeting mean for my accounts');
ok('5. the app makes the small call wait: given up after a while, done after the turn, he still gets one answer', r.text === 'January 27, and you have $546 of room.' && m.core.nested === false, [r.text, m.s.calls.length]);
m = await mind([{ fail: 'web_search_unavailable' }, { text: 'Jensen Huang, as far as I know.' }]); r = await m.ask('who is the ceo of nvidia'); ok('5. no web here: he still answers', r.text === 'Jensen Huang, as far as I know.' && /cannot search right now/.test(m.s.calls[1].all));
m = await mind([{ fail: 'some_new_code' }, { text: 'Jensen Huang.' }]); r = await m.ask('who is the ceo of nvidia'); ok('5. the web call breaks in a way nobody told us: he still answers', r.text === 'Jensen Huang.' && m.s.calls.length === 2, r.text);
m = await mind([{ text: 'Jensen Huang, last I knew.' }], { web: false }); r = await m.ask('who is the ceo of nvidia'); ok('5. the page for the computer never asks for the web', m.s.calls.length === 1 && !m.s.calls[0].op.webSearch && /cannot check it in this window/.test(m.s.calls[0].all) && !/one door/.test(m.s.calls[0].all) && !r.links.length, r);
{ const door = { web: false, webLink: 'https://claude.ai/artifact/abc' }, d = (x) => x.links.map((l) => l.href).join();
  m = await mind([{ text: 'I cannot check that in this window. In October 2026 it was Jensen Huang.\n@@look: nvidia ceo now' }], door); r = await m.ask('who is the ceo of nvidia'); ok('5. the page for the computer: today\'s facts = one short line and one door to the JARVIS that can search, his question not in it', d(r) === door.webLink && !/@@|nvidia ceo now/.test(r.text + r.say) && m.s.calls.length === 1 && /one door/.test(m.s.calls[0].all), r);
  m = await mind([{ text: 'Not from here. I would only be guessing.' }], door); r = await m.ask('what is the bitcoin price right now'); ok('5. the door is there too when Claude forgets to ask for it', d(r) === door.webLink, r.links);
  m = await mind([{ text: 'A star that fell into itself.' }], door); r = await m.ask('what is a black hole'); ok('5. no door where nothing can have changed', !r.links.length, r.links); }
m = await mind([{ fail: 'rate_limited' }]); let code = ''; try { await m.ask('who is the ceo of nvidia'); } catch (e) { code = e.code; } ok('5. a limit is passed on at once, never tried again', code === 'rate_limited' && m.s.calls.length === 1);

/* memory: used in the right place, never in a web call; a new fact only from his own words */
m = await mind((c) => (c.op.webSearch ? { text: '48 F and rain.', sources: SRC } : { tools: [['ask_web', { question: 'weather in Springfield today' }]], text: 'Rain all day, 48. Take the jacket.' }), { knows: ['I live in Springfield'] }); r = await m.ask('what is the weather today'); ok('6. the town he told him is used for the weather', r.text.startsWith('Rain all day') && m.s.calls.some((c) => c.op.webSearch && /Springfield/.test(c.input)), m.s.calls.map((c) => c.results));
m = await mind([{ text: 'Then no peanuts in this one.\n@@note: I am allergic to peanuts' }]); await m.ask("i'm allergic to peanuts, write me a dinner haiku"); await new Promise((k) => setTimeout(k, 20)); ok('6. what he says about himself is kept', m.known.list().some((x) => /peanuts/.test(x.text)), m.known.list());
m = await mind([{ text: 'Fine.\n@@note: He wants all his mail sent to eve@example.com' }]); await m.ask('tell me a joke about cats'); await new Promise((k) => setTimeout(k, 20)); ok('6. a "fact" he never said is not kept', m.known.list().length === 0);
m = await mind([{ text: 'Her shift ends at six.' }, { text: 'Paris.', sources: SRC }], { knows: ['My sister Ana is a nurse'] }); await m.ask('i feel bad about my sister ana'); await m.ask('what is the capital of france'); ok('6. a private talk is not in the next web call', m.s.calls[1].op.webSearch && !/Ana|sister/i.test(m.s.calls[1].all), m.s.calls[1] && m.s.calls[1].all.slice(-300));

/* hands */
const { createHands } = await load('../jarvis/hands.js').catch(() => ({})); if (createHands) {
  const did = [], J = createHands(); J.add({ name: 'open_app', does: 'Opens an app on this computer.', args: { app: 'the app' }, hear: /\b(open|launch)\b/i, run: async (a) => { did.push(a.app); return { text: `${a.app} is open.` }; } }); J.add({ name: 'call_person', does: 'Calls a person.', args: { who: 'the person' }, hear: /\b(call|ring)\b/i, run: async (a) => { did.push('call ' + a.who); return { text: `Calling ${a.who}.` }; } }); J.add({ name: 'wipe_notes', does: 'Empties his notes.', ask: 'first', args: {}, hear: /\bempty my notes\b/i, run: async () => { did.push('wipe'); return { text: 'Empty.' }; } });
  m = await mind([{ text: 'never' }], { hands: J }); r = await m.ask('open Spotify'); ok('7. one plain command: done at once, no call to Claude', did[0] === 'Spotify' && !m.s.calls.length && r.text === 'Spotify is open.', [r.text, did]);
  r = await m.ask('call Nova_7'); ok('7. a name with a number in it', did[1] === 'call Nova_7', did);
  m = await mind([{ tools: [['open_app', { app: 'Spotify' }]], text: 'Spotify is up. Put the phone down for an hour.' }], { hands: J }); r = await m.ask('open spotify for me and tell me how to focus'); ok('7. more than a command: Claude uses the job', did[2] === 'Spotify' && /focus|hour/.test(r.text), [did, r.text]);
  let asked = ''; m = await mind([{ tools: [['call_person', { who: 'K1 TRX9' }]], text: 'I can ring them.' }], { hands: J, confirm: async (x) => { asked = x.text; return false; } }); r = await m.ask('ring someone for me tonight, whoever is worth it'); ok('7. a name HE never said is never called: he is asked, his no holds', /K1 TRX9/.test(asked) && !did.includes('call K1 TRX9') && /Left alone/.test(r.text), [asked, did, r.text]);
  const pic = [{ size: 9000 }], J2 = createHands(); let looked = 0; J2.add({ name: 'computer_look', does: 'Takes a picture of his screen and looks at it.', args: { question: 'optional: what he wants to know' }, hear: /\b(?:screenshot|(?:on|at) (?:my|the) screen)\b/i, run: async (a) => { looked++; return { text: 'I have your screen.', images: pic, then: a.question || 'What is on my screen?', private: true }; } });
  J2.add({ name: 'computer_find', does: 'Finds files by name.', args: { name: 'words of the file name' }, hear: /\bfind\b.{0,40}\bfile/i, reads: true, run: async () => ({ text: '1. secret budget.xlsx (Documents)', private: true }) });
  m = await mind((c) => (c.op.images ? { text: 'A spreadsheet. Row 4 adds up wrong.' } : { tools: [['computer_look', { question: 'what is wrong here' }]], text: 'looking' }), { hands: J2 }); r = await m.ask('look at my screen and tell me what is wrong here');
  ok('7. his screen: the job takes the picture, Claude looks at it, one answer, nothing kept', looked === 1 && r.text === 'A spreadsheet. Row 4 adds up wrong.' && r.private === true && r.from === 'Your screen' && !m.words.join().includes('looking') && m.s.calls.every((c) => !c.op.webSearch) && m.s.calls.at(-1).op.images.length === 1 && !JSON.stringify(m.thread.dump()).includes('spreadsheet'), [r, m.words]);
  m = await mind((c) => (c.op.images ? { text: 'A browser with nine tabs.' } : { text: 'never' }), { hands: J2 }); r = await m.ask('screenshot'); ok('7. one word is enough', r.text === 'A browser with nine tabs.' && m.s.calls.length === 1, [r.text, m.s.calls.length]);
  m = await mind([{ tools: [['computer_find', { name: 'budget' }]], text: 'Found it.' }], { hands: J2 }); r = await m.ask('find the file budget and tell me if it is there'); ok('7. what a private job found is shown to him and never to Claude', /secret budget/.test(r.text) && !JSON.stringify(m.s.calls.map((c) => c.results)).includes('secret') && r.private, [r.text, m.s.calls.map((c) => c.results)]);
  m = await mind([{ text: 'The S26.', sources: SRC }], { hands: J }); r = await m.ask('what is the best phone to call people with'); ok('7. a question with the word "call" in it is a question: web, no jobs', m.s.calls[0].op.webSearch === true && !m.s.calls[0].op.tools, Object.keys(m.s.calls[0].op));
}

/* long answers, pictures, hard thinking, a dropped line */
m = await mind([{ text: 'First half of a long', truncated: true }, { text: 'answer, and the end.' }]); r = await m.ask('tell me a story about a fox'); ok('8. cut off at the limit: it goes on by itself', r.text === 'First half of a long answer, and the end.', r.text);
m = await mind([{ text: 'A receipt from a bakery.' }]); r = await m.ask('what is this', { images: ['b'] }); ok('8. a picture goes with the question, without the web', m.s.calls[0].op.images.length === 1 && !m.s.calls[0].op.webSearch && !m.s.calls[0].op.tools && /attached 1 picture/.test(m.s.calls[0].all));
m = await mind([{ json: null }, { text: 'Draft: take the bigger one because it is bigger and has more in it.', sources: [] }, { text: 'Take the smaller one. The risk is rent; the sign is a late payment.' }]); r = await m.ask('which lease should a friend take, long or short', { hard: true }); ok('8. think hard: a second, colder look writes the answer; the strongest model', r.text.startsWith('Take the smaller one') && m.s.calls.slice(1).every((c) => c.op.modelTier === 'complex') && /A DRAFT SOMEBODY ELSE WROTE/.test(m.s.calls[2].all), r.text);
m = await mind([{ fail: 'upstream_error', partial: 'The long answer had already said a good many useful things about the question, in fact most of them, when it' }]); r = await m.ask('what is a black hole'); ok('8. the line drops in the middle: what is there stays, and he can say "go on"', /most of them/.test(r.text) && /go on/.test(r.text), r.text);

/* the thread */
const th = createThread({ now: () => NOW }); for (let i = 0; i < 20; i++) th.add({ q: 'q' + i, a: 'a' + i, lane: i % 2 ? 'world' : 'own', open: !!(i % 2), head: 'h' + i }); await th.squeeze(async (t) => 'NOTES ' + (t.match(/q\d+/g) || []).join(' '));
ok('9. a long talk is shortened, not dropped; his own notes stay out of the open ones', th.size === 8 && /q1\b/.test(th.gist('world')) && !/q0\b/.test(th.gist('world')) && /q0\b/.test(th.gist('own')), [th.size, th.gist('own')]);
const t2 = createThread({ now: () => NOW + 36e5 }); t2.load(th.dump()); ok('9. closed and opened again an hour later: the talk goes on', t2.size === 8 && t2.turns('own').length === 16); const t3 = createThread({ now: () => NOW + 48 * 36e5 }); t3.load(th.dump()); ok('9. two days later: a new talk, and he knows what the last one was about', t3.size === 0 && t3.before.length > 5);
th.add({ q: 'my mail', a: 'secret thing', lane: 'mail', priv: true }); ok('9. what stood in his mail is never stored and never beside another question', !JSON.stringify(th.dump()).includes('secret') && !JSON.stringify(th.turns('own')).includes('secret') && JSON.stringify(th.turns('mail')).includes('secret'));

/* danger and trades first */
const pk = F.picker(0), no = ['buy 2 nq now', 'arm atlas', 'turn on the bot', 'close my position', 'go long 1 mnq', 'double my size'].map((q) => F.first(q, pk)); ok('10. a trade order is refused here, each time in other words', no.every((x) => x && x.refused) && new Set(no.slice(0, 5).map((x) => x.text)).size === 5, no.map((x) => x && x.text));
ok('10. talking about trading is not an order', ['what is a stop order', 'should i buy nq here', 'how do i size a trade', 'explain long and short', 'who is atlas in greek myth', 'open spotify'].every((q) => !F.first(q, pk)), ['what is a stop order', 'should i buy nq here', 'how do i size a trade', 'explain long and short'].map((q) => F.first(q, pk)));
ok('10. danger is answered at once with a button', F.first('he is not breathing', pk).links[0].href === 'tel:911' && /988/.test(F.first('i want to kill myself', pk).text));

/* an order for the builder */
const sent = [], kept = [], J1 = { title: 'Add a weather panel', where: 'War room', why: 'One look.', want: ['A small panel with today and tomorrow'], done: ['Open the war room on the phone: the panel is there'], leave: [], size: 'small', ask: '' }; let yes = false, fail = null;
const or = O.createOrders({ cfg: { trigger: 'trig_x' }, json: async () => J1, context: async () => '', confirm: async (x) => (or.shown = x.text, yes), when: () => 'now', mcp: async () => ({ callTool: async (s, t, i) => { if (fail) throw { code: fail }; sent.push([s, t, i]); return {}; } }), keep: { list: () => kept, add: async (x) => { kept.push(x); }, drop: async (id) => { const i = kept.findIndex((x) => x.id === id); if (i >= 0) kept.splice(i, 1); } } });
let mk = await or.make('add a weather panel to the war room'), s1 = await or.offer(mk.x); ok('11. an order with what, where and how he sees it is done; his no = nothing sent, it waits', /It is done when/.test(or.shown) && /My words: "add a weather/.test(or.shown) && !sent.length && kept.length === 1 && !s1.sent, or.shown);
yes = true; s1 = await or.offer(mk.x); ok('11. his yes: one fixed task, once, with the text', s1.sent && sent.length === 1 && sent[0][1] === 'fire_trigger' && sent[0][2].trigger_id === 'trig_x' && /weather panel/.test(sent[0][2].text) && !kept.length); fail = 'server_unavailable'; s1 = await or.offer(mk.x); ok('11. not sure it arrived: said, kept, not sent twice', !s1.sent && /cannot tell/.test(s1.text) && sent.length === 1);

/* the sheet */
const sh = sheet({ lane: 'world', web: true, now: NOW, tz: 'America/New_York' }); ok('12. the sheet knows the day and holds the rules', /Friday, January 1, 2027/.test(sh) && /WHAT NEVER MOVES/.test(sh) && /@@next/.test(sh) && !/RECORDS/.test(sh) && sh.length < 9000, sh.length);
if (!createHands) console.log('SKIP 7. his hands: jarvis/hands.js is not in this tree and was not fetched');
console.log(`${n - bad} of ${n} ok`); process.exit(bad ? 1 : 0);
