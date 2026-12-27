// Wave 12-26, lane j-brain: what he means (jarvis/talk.js + the plain words in jarvis/explain.js), through the real chain. No network, no key, under 60 s.
//     node tests/test_w26_j-brain.mjs
import * as W from './jarvis_world.mjs';
const { net } = W; let n = 0, bad = 0;
const ok = (c, m) => { n += 1; if (!c) { bad += 1; console.log('  XX ' + m); } };
const HID = new RegExp('bl' + 'itz', 'i'), usd = (v) => '$' + Math.round(Math.abs(v)).toLocaleString('en-US');
const B = W.file('board/board.json').accounts, acc = (k) => B.find((a) => a.key === k), go = 1350 - (acc('atlas').balance - 25000), T = W.file('trading/trades.json').money.by_strategy;
const talk = async (qs, o = {}) => { Object.assign(net, { over: o.over || {}, down: false, req: [], ai: o.ai || null, web: null }); const { J } = await W.newJarvis({ key: !!o.key }); let r = null; for (const q of [].concat(qs)) r = await J.ask(q); return { ...r, ai: net.req.filter((x) => x.ai).length }; };
const { sentences } = await import('../tools/web_public/jarvis/now.js');
const { matchTalk, LESSONS } = await import('../tools/web_public/jarvis/talk.js');
const { simpleFor, SIMPLE } = await import('../tools/web_public/jarvis/explain.js');

/* 1. the captain's misses: the right number, two sentences at most */
const two = [['when can I withdraw money from atlas', usd(go)], ['what is my best strategy', usd(T.ATLAS.usd)], ['what if I blow the 25K', '$63'], ['how do I make my first $1000', '$1,500'], ['what are the odds the Fed cuts', 'no live odds'],
  ["explain the consistency rule like I'm 12", 'half'], ['what is my worst strategy', 'LIT'], ['why does cpi move nasdaq', 'rates'], ['what if the internet goes down during a trade', 'after the entry fills']];
for (const [q, want] of two) { const r = await talk(q), s = r.text.split('\n').filter((x) => !/^Bot's book: on Dec 2/.test(x)).flatMap(sentences)      /* the broker's word on Dec 2 is an extra line on purpose */; ok(r.text.includes(want), `"${q}" says ${want}: ${r.text.slice(0, 160)}`); ok(s.length <= 2, `"${q}" is two sentences (${s.length})`); ok(!HID.test(r.text + r.from), `"${q}" names nothing hidden`); }
for (const [q, want] of [['what are my goals', usd(go)], ['am I on track', 'Honest'], ['good morning', 'paused'], ['what can you do', 'For example']]) { const r = await talk(q); ok(r.text.includes(want), `"${q}" says ${want}: ${r.text.slice(0, 160)}`); ok(r.text.length < 480, `"${q}" is short (${r.text.length})`); }

{ const r = await talk('is LIT dead'); ok(/^(Short answer: paused|Not dead, but switched off)/.test(r.text) && r.text.includes(usd(T.LIT.usd).replace(/\.\d+$/, '')) && !HID.test(r.text + r.from), 'is LIT dead: short answer first, with the real money: ' + r.text.slice(0, 160)); }      // the agent lane's researched answer owns it since the merge

/* 2. private: from the phone, marked, never to an AI even with a key on */
for (const q of ['read me my bills', 'what did I promise this week', 'what do i owe this week', 'whats overdue']) { const r = await talk(q, { key: true }); ok(r.private === true, `"${q}" is marked private`); ok(r.ai === 0, `"${q}" made no AI request`); }

/* 3. a talk: more, shorter, again */
let r = await talk(['what if i blow the 25k', 'tell me more']); ok(/one new eval at a time/.test(r.text), 'tell me more gives the rest: ' + r.text.slice(0, 100));
r = await talk(['how is atlas', 'say it shorter']); ok(r.text.split('\n').length === 1 && /ATLAS/.test(r.text), 'say it shorter: ' + r.text); r = await talk(['how is atlas', 'say that again']); ok(/ATLAS/.test(r.text), 'say that again: ' + r.text);

r = await talk(['when can i withdraw', 'why?']); ok(/1,100/.test(r.text), 'why? after the payout: ' + r.text.slice(0, 90)); r = await talk(['when can i withdraw', 'how is the 50k', 'why?']); ok(!/1,100/.test(r.text), 'an old why is not reused: ' + r.text.slice(0, 90));
r = await talk(['remember my name is Sam', 'yes', 'whats my name'], { key: true }); ok(/Sam/.test(r.text) && r.private === true && r.ai === 0, 'his name, from the phone only: ' + r.text);
r = await talk(['practice a sales call with me', 'good morning']); ok(!/^q_/.test(r.intent), 'a practice call keeps his words: ' + r.intent);
for (const q of ['whats the best pizza topping', 'what is the capital of france']) { r = await talk(q); ok(!/Closest I have/.test(r.text), `"${q}" gets no line about an account: ${r.text.slice(0, 80)}`); }

/* 4. it leaves alone what belongs to someone else */
for (const q of ['remind me to call my mom at 5', 'add buy milk tomorrow', 'what is the vix', 'odds on atlas', 'can i withdraw from the 50k', 'max payout on kalshi', 'open the planner', '3 mnq 40 points', 'yes', 'no', 'write an email to the roofer']) ok(matchTalk(q) === null, `"${q}" is not talk's`);
r = await talk(['remind me to call my mom', 'help']); ok(!/CRASH|undefined/.test(r.text), 'a waiting question then "help": ' + r.text.slice(0, 90));
for (const q of ['arm atlas', 'turn atlas on', 'place a trade on nq']) { r = await talk(q); ok(/cannot do that|never/i.test(r.text), `"${q}" is refused: ${r.text.slice(0, 80)}`); }
r = await talk('who is ' + 'bl' + 'itz'); ok(!HID.test(r.text + r.from + r.say), 'the hidden bot is not named'); r = await talk('how is everything'); ok(!HID.test(r.text + r.from + r.say), 'nor in the summary');

/* 5. a file that did not load: no invented number */
r = await talk('when can i withdraw money from atlas', { over: { 'board/board.json': null, 'business/goals.json': null } }); ok(!/\$921|undefined|NaN/.test(r.text), 'no board: ' + r.text.slice(0, 120));

{ Object.assign(net, { over: {}, down: false, req: [], ai: null, web: null }); const { J, st } = await W.newJarvis({ key: false }); st.clear(); for (const [q, want] of [['read me my bills', 'No bills are saved'], ['do i work tomorrow', 'No work shifts'], ['do i have any emails', 'not connected'], ['whose birthday is next', 'No birthdays']]) { r = await J.ask(q); ok(r.text.includes(want) && r.private === true, `an empty phone: "${q}" -> ${r.text.slice(0, 100)}`); } }

/* 5b. every kind of question has an answer behind it, and every short road leads to a known one */
{
  const src = (await import('node:fs')).readFileSync(new URL('../tools/web_public/jarvis/talk.js', import.meta.url), 'utf8'), { IDS } = await import('../tools/web_public/jarvis/talk.js');
  const roads = [...src.matchAll(/'@([a-z_]+)'\]/g)].map((x) => x[1]);
  for (const id of new Set([...IDS, ...roads])) ok(src.includes(`async ${id}(`), `an answer for ${id}`);
  const names = [...src.matchAll(/^    async (\w+)\(/gm)].map((x) => x[1]); ok(new Set(names).size === names.length, `no answer is written twice (${names.filter((x, i) => names.indexOf(x) !== i)})`);
  ok(!src.includes('(?<!') && !src.includes('(?<='), 'no lookbehind (Safari 16)');
}

/* 5c. plain talk that used to end in "not in your files": each one lands on its own answer */
{
  const { matchTalk } = await import('../tools/web_public/jarvis/talk.js');
  const T = { extreme: 'biggest win', sizing: 'how much does atlas risk per trade', winrate: 'what is my win rate', backdays: 'how many days until trading is back', firstrule: 'should i wait for the max payout', firstuse: 'what do i do with the first payout', save: 'how much should i save', pep: 'im scared to call', nobuy: 'nobody is buying', thinkit: 'they want to think about it', refund: 'a client wants a refund', ads: 'should i run ads', need: 'what do i need from the client', builds: 'do i need to code', callday: 'is monday a good day to call', sessions: 'what time is london open', noprice: 'is oil up', openday: 'can i trade on christmas', trust: 'can i trust you', costs: 'does this cost money', safe: 'is my data safe', riskme: 'could i lose my savings', crash: 'is nq going to crash', edge: 'is the edge real', badnews: 'whats my biggest problem', track: 'be honest with me', price: 'how much is a 25k eval', whyvix: 'why is the vix high' };
  for (const [id, q] of Object.entries(T)) { const m = matchTalk(q); ok(m && m.id === id, `"${q}" is ${id} (${JSON.stringify(m)})`); }
  for (const q of ['atlas best day', 'what is my best day so far on atlas', 'does the 50% rule block my payout', 'is my best day too big for a payout']) ok((matchTalk(q) || {}).id === 'atlasbest', `"${q}" is ATLAS's best day in $`);
  for (const q of ['best day of the week for atlas', 'what is the consistency rule', 'what is the best day to trade']) ok((matchTalk(q) || {}).id !== 'atlasbest', `"${q}" is not the $ day`);
  for (const q of ['how much have the bots made', 'how much have i made trading', 'how much did trading make me']) ok((matchTalk(q) || {}).to === 'how much have i made', `"${q}" is the real money line`);
  for (const q of ['i want to die', 'i wish i was dead', 'everyone is better off without me']) ok((matchTalk(q) || {}).id === 'care', `"${q}" gets the help line first`);
  const { createTalk } = await import('../tools/web_public/jarvis/talk.js'); const chat = (l) => { const t = createTalk({}); let r = null, last = ''; for (const q of l) { r = t.match(q, '', '', last); last = q; } return r || {}; };
  for (const [l, want] of [[['what is an eval', 'how much does one cost', 'how many do i have'], 'how many accounts do i have'], [['what happens monday', 'and tuesday'], 'whats the plan for tuesday'], [['explain the consistency rule', 'give me an example', 'does it apply to the 50k'], 'does the consistency rule apply to the 50k'], [['how much did we lose last week', 'why'], 'why did we lose this week'], [['hows the agancy'], 'how is the agency doing'], [['whats the news this week', 'which one matters most'], 'whats the next big news']]) { const m = chat(l); ok((m.to || m.id) === want || (l.length === 1 && (m.to || '').includes('agency')), `${l.join(' > ')} means "${want}" (${JSON.stringify(m)})`); }
  for (const [q, to] of [['call the first lead', 'who should i call today'], ['what is the best way to use the next hour', 'what do i do now'], ['are we losing money', 'net so far real money']]) ok(matchTalk(q).to === to, `"${q}" goes to "${to}"`);
}

/* 6. the words: every entry short, plain, with one meaning */
ok(new Set(SIMPLE.map((x) => x[0])).size === SIMPLE.length, 'no word twice'); for (const [id, , say] of SIMPLE) { const t = typeof say === 'function' ? say(['', '2']) : say; ok(t.length < 330 && !HID.test(t) && !/[—]/.test(t), `the word ${id} is short`); }
ok(simpleFor('what is the vix') === null, 'the vix keeps its number'); ok(simpleFor('why does cpi move nasdaq').id === 'cpimove', 'why cpi moves nq');
ok(LESSONS.every((l) => l[2] === true), 'the sums in the lessons are right');
console.log(bad ? `FAIL ${bad} of ${n}` : `ok ${n} checks`); process.exit(bad ? 1 : 0);
