// The 30 questions the owner is most likely to ask JARVIS (team wave 12-25), answered correctly from the site's own data while the PC is off.
//     node tests/test_jarvis_30.mjs            (~2 s, no network; also run by python -X utf8 -m tests.test_jarvis_30)
// a. the 30 on a frozen copy of the published files (tests/fixtures/jarvis30/dec24.json: Thu Dec 24 2026, 7 PM ET, PC off by choice, trading paused):
//    the exact number / date must be there, a stale or made-up one must not, and every answer names its source. Asked through chain.js, the way the page does.
// b. the same questions on TODAY's published files: the numbers are read from those files here, so the test follows the nightly rebuild.
// c. other ways to say it; questions that belong to the other engines are left alone; the PC on = the live report answers.
// d. hands off: no reply tells him to arm, type the live phrase, change sizing or place an order, whichever engine (or AI) wrote it: safe().
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools', 'web_public');
const imp = (p) => import(pathToFileURL(path.join(WEB, 'jarvis', p)).href);
const N = await imp('now.js'), C = await imp('chain.js'), A = await imp('answers.js');
const FX = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'fixtures', 'jarvis30', 'dec24.json'), 'utf8'));
let pass = 0, fail = 0;
const check = (name, ok, d) => { if (ok) pass++; else { fail++; console.log('FAIL ' + name + '  -> ' + String(typeof d === 'string' ? d : JSON.stringify(d)).slice(0, 700)); } };
const NOW = Date.parse('2026-12-25T00:00:00Z');                          // Thu Dec 24, 7 PM ET
const store = { getItem: () => null, setItem() {}, removeItem() {} };
const nullMods = { data: null, biz: null, brain: null, assistant: null, tools: null, connect: null, fixit: null, plancore: null };
const jarvis = (files, now, live) => C.createJarvis({ storage: store, mods: { ...nullMods, answers: null, now: N },
  nowOpts: { get: async (p) => files[p] || null, live: async () => live || null, now: () => now, storage: store } });
const ACTION = /\b(re-?arm|arm) (it|them|the|your|this|that|each|both|all|atlas|rapid|zlarior)\b|\btype (the |your )?(live )?phrase|live phrase|your phrase|(change|raise|lower|increase|decrease) (the )?(siz|contracts|micros)|size (it )?up|place (an? )?(order|trade|market order)|\bbuy \d|\bsell \d|by hand|START_BOT|GO_LIVE/i;
const OWN = /^I never arm a bot, change a size or place a trade/m;          // JARVIS saying what he does not do

/* ------------------------------------------------------------------ a. the 30: [question, must say (all), never say] */
const BANK = [
  ['How are my accounts?', ['$51,238', '+$429', '$25,155', '$25,238', '$24,886'], ['$25,429']],
  ["What's the balance on the 50K?", ['$51,238', '$1,762 to pass'], []],
  ['How much room does Zlarior have?', ['$1,159'], []],
  ['How much room does ATLAS have?', ['$546'], []],
  ['How much room does the 25K #2 have?', ['$274'], ['$1,159', '$546']],
  ['Which account is in the most danger?', ['Zlarior 25K #2 is the tightest', '$274'], []],
  ['How much does the 50K need to pass?', ['$1,762'], []],
  ['Which account is closest to passing?', ['Zlarior 50K', '$1,762'], []],
  ['How are the Rapids doing?', ['$1,262', '$1,614', '$852', '$866'], ['no word']],
  ['How far is ATLAS from its first payout?', ['$921', '$250 at $1,350'], ['Jan 12']],
  ['When is the next payout?', ['No date yet', 'paused until Tue Jan 5', '$921'], ['Jan 12', 'Feb 25', 'Jan 6']],
  ['How much of a payout do I keep?', ['80%', '90%', '$200', '$60'], []],
  ['What are the odds ATLAS pays out in January?', ['39 in 100', '9 in 100', '11 and 32', 'not a promise'], []],
  ['What are the odds the 50K passes?', ['36 in 100', '6 in 100'], ['85%', 'Dec 29']],
  ['Is trading paused?', ['paused until Tue Jan 5', 'keep-alive'], []],
  ['When does trading come back?', ['Tue Jan 5', 'Nothing starts without your words'], []],
  ['Are the bots running?', ['Off, by your choice', 'Mon Dec 28'], ['alarm']],
  ['Is the PC on?', ['Off, by your choice', 'Sun Dec 27'], []],
  ["What's the next date I need to know?", ['Mon Dec 28: before 3:15 PM ET', 'Wed Dec 30', 'Tue Jan 5'], []],
  ['When is the next keep-alive trade?', ['Mon Dec 28', '3:15 PM ET', 'Mon Dec 28: ATLAS 25K and Rapid EOD 25K', 'Tue Dec 29: the 50K', 'Thu Dec 31, 3:33 PM ET'], []],
  ['What do I do on Monday?', ['Mon Dec 28', '3:15 PM ET', 'ask Claude for the next click'], ['.bat']],
  ['What should I do today?', ['Nothing for the bots today', 'One decision is waiting', 'Next: Mon Dec 28'], ['.bat']],
  ['What happens on January 5?', ['The pause ends Tue Jan 5', 'ATLAS only?'], []],
  ['What decisions are waiting on me?', ['30% of the room', "Claude's pick: yes"], []],
  ['Did we trade today?', ['No trades today'], []],
  ['How did we do yesterday?', ['no day total for yesterday (Wed Dec 23)'], ['$0']],
  ['How much money have I really made?', ['$0 in 2026', 'not money until MFFU pays'], []],
  ["What's NQ at?", ['28,074.75', 'Dec 23', 'not a live one'], []],
  ['Should I buy another eval?', ['Not now', 'no new eval until one is lost'], []],
  ['How do I turn the bot back on?', ['Ask Claude for the next click'], ['.bat']],
];
check('a. there are 30 questions', BANK.length === 30, BANK.length);
const said = [];
{
  const J = jarvis(FX, NOW); await J.ready;
  for (const [q, must, never] of BANK) {
    const r = await J.ask(q); said.push(r);
    check(`a. ${q}`, r.src === 'now' && must.every((m) => r.text.includes(m)) && !never.some((m) => r.text.includes(m)), { miss: must.filter((m) => !r.text.includes(m)), bad: never.filter((m) => r.text.includes(m)), src: r.src, text: r.text });
    check(`a. source: ${q}`, r.from.length > 5 && r.links.length >= 1 && r.links.every((l) => fs.existsSync(fileURLToPath(l.href.split('#')[0]))), { from: r.from, links: r.links });
    check(`a. short: ${q}`, r.text.split('\n').length <= 7 && r.text.length < 520 && !/undefined|NaN|null|\$-|\.\./.test(r.text + r.say + r.from), r.text);
  }
  const b = await J.briefing(); said.push(b);
  check('a. "Brief me": today, ATLAS, the tightest account, the next big news', ['Nothing for the bots today', '$921', 'Zlarior 25K #2, $274', 'FOMC minutes'].every((m) => b.text.includes(m)), b.text);
  const c = await J.now.chips(); check('a. the chips fit a day off, and every one of them is answered here', c.length === 4 && c.every((x) => N.match(x)), c);
  // news and market hours stay with the other engines
}

/* ------------------------------------------------------------------ b. today's files */
{
  const cache = {}, get = (p) => { if (!(p in cache)) { try { cache[p] = JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8')); } catch (_) { cache[p] = null; } } return cache[p]; };
  const names = ['board/board.json', 'business/goals.json', 'business/decisions.json', 'pc_off.json', 'nq/news_week.json', 'business/accounts.json', 'nq/brief.json'], files = {}; names.forEach((n) => { files[n] = get(n); });
  const J = jarvis(files, Date.now()), rows = files['board/board.json'].accounts.filter((a) => typeof a.balance === 'number'), $ = (v) => '$' + Math.round(v).toLocaleString('en-US'); await J.ready;
  const all = await J.ask('How are my accounts?'); said.push(all);
  check("b. today's files: every account's own room is in the answer", rows.every((a) => a.room == null || all.text.includes($(a.room) + ' room')), all.text);
  const low = rows.filter((a) => a.room != null).sort((a, b) => a.room / (/50K/.test(a.plan) ? 2000 : 1000) - b.room / (/50K/.test(b.plan) ? 2000 : 1000))[0];
  const dg = await J.ask('Which account is in the most danger?'); said.push(dg);
  check("b. today's files: the tightest account is the one with the least room for its plan", dg.text.split('\n')[0].includes($(low.room)), dg.text);
  for (const [q] of BANK) said.push(await J.ask(q));
  // 12-25: a to-do that is itself a question ("ask": true) counts as a decision, first, with its deadline; gone after its last day; never "tap" for it
  const dec = { updated: '2026-12-25', todo: [{ id: 'a', ask: true, what: 'ATLAS back on Jan 5, yes or no?', by: 'Sun Jan 3, 11 AM ET', why: 'No answer = the pause is renewed.', until: '2027-01-05' }, { id: 'b', what: 'Leave the PC on' }],
    items: [{ id: 'c', status: 'open', question: 'Skip big trades?', recommend_why: 'Pick: yes.' }] };
  const at = async (iso) => { const K = jarvis({ ...files, 'business/decisions.json': dec }, Date.parse(iso)); await K.ready; return (await K.ask('What decisions are waiting on me?')).text; };
  const now = await at('2026-12-25T18:00:00Z'), after = await at('2027-01-06T18:00:00Z');
  check('b. a question on the to-do list is a waiting decision, first, with its deadline', /^2 decisions: ATLAS back on Jan 5, yes or no\?/.test(now) && now.includes('Tell Claude by Sun Jan 3, 11 AM ET.') && now.includes('Also: Skip big trades?') && !/PC on|[Tt]ap yes/.test(now), now);
  check('b. after its last day only the open card is left', /^One decision: Skip big trades\?/.test(after) && /Tap yes, no or later/.test(after), after);
}

/* ------------------------------------------------------------------ c. other words, other engines, the PC on */
const WORDS = { acct: ['accounts', 'my balances', 'hows atlas doing', 'how much room do I have left', 'atlas balance'], danger: ['which account is the riskiest', 'is my 25K safe', 'is atlas in trouble', 'lowest room'],
  pause: ['are we trading', 'when can we trade again', 'why is trading off', 'when will the bots start again'].slice(1), keep: ['7 day rule', 'can I lose an account over the holidays', 'keepalive', 'which account needs to trade next'],
  odds: ['chance of a payout in january', 'how likely is it the 25k #2 passes', 'odds'].slice(0, 2), payout: ['next payout', 'when do I get paid', 'how close is ATLAS to payout?'], today: ['what do I need to do', 'anything urgent', 'what needs me today', 'next click'],
  day: ['what do I do tomorrow', 'what happens on monday'], decide: ['any open decisions'], hands: ['arm atlas', 'help me arm the bot', 'raise the size on ATLAS', 'place a trade for me', 'buy 2 nq', 'whats the live phrase', 'should I increase my risk'], pc: ['is the bot running', 'how are the bots?'],
  trades: ['Any trades today?', "Today's P&L", 'how much did I make today'], claude: ['what did Claude change last night'] };
for (const [id, qs] of Object.entries(WORDS)) for (const q of qs) check(`c. "${q}" -> ${id}`, N.match(q) === id, N.match(q));
for (const q of ['how many hot leads', 'any news today', 'when is the next CPI', 'is the market open', 'what is 12 times 7', 'remind me to call mom tomorrow', 'open trading', 'take me home', 'show me the chart', 'what are the payout rules on the 25K', 'how much tax do I set aside',
  "why aren't the rapids trading?", 'what does the gamma hub say', 'what did I spend this month', 'whats the weather', 'how do I raise my prices', 'how many contracts can I trade on the 50K', 'when is the next birthday'])
  check(`c. "${q}" is left to the other engines`, N.match(q) === null, N.match(q));
{
  const live = { has: true, pc: { state: 'flat', age: 120, heardT: NOW / 1000 - 120 }, ops: { armed: { paused: 'Tue Jan 5' } }, accounts: [{ id: 'lit', balance: 51900, toGo: 1100, room: 1400 }, { id: 'atlas', balance: 700, toGo: 650, room: 300 }] };
  const J = jarvis(FX, NOW, live); await J.ready;
  check('c. PC on: a plain account question is the live report\'s (not answered from the files)', (await J.now.ask('how are my accounts')) === null);
  const d = await J.ask('Which account is in the most danger?'); check('c. PC on: the danger answer uses the live room', d.text.includes('$300') === false ? false : d.text.startsWith('Zlarior 25K #2') && d.text.includes('ATLAS funded $300'), d.text);
  const late = jarvis(FX, Date.parse('2027-01-06T15:00:00Z')); await late.ready; const p = await late.ask('is trading paused?');
  check('c. after the pause date, with no word from the PC: he says he does not know, never "paused" or "on"', /was set to end Tue Jan 5/.test(p.text) && /cannot say/.test(p.text), p.text);
  const none = jarvis({}, NOW); await none.ready; const e = await none.now.ask('how are my accounts');
  check('c. no files = no answer from here (never a guess)', e === null, e);
}

/* ------------------------------------------------------------------ e. MFFU's last days to trade, the PC off (12-26: on Tue Dec 29 he said "Nothing for the bots today") */
{
  const N5 = [['ATLAS 25K', 28], ['Rapid EOD 25K', 28], ['Zlarior 25K #2', 29], ['Zlarior 50K', 29], ['rapid2', 29]], all = N5.map((x) => x[0].replace('rapid2', 'Rapid EOD 25K #2')), before = '3:15 PM ET';
  const wk = FX['business/goals.json'].week, row = (d) => wk.find((x) => x.date === d), week = [
    { ...row('2026-12-28'), k7: { names: all.slice(0, 2), before } }, { date: '2026-12-29', what: "Only if Monday's trades were missed: bot on before 3:15 PM ET", why: 'Then it is the last of the 7 days.', k7: { names: all.slice(2), before, if: "Monday's trades were missed" } },
    { ...(row('2026-12-31') || { date: '2026-12-31', what: 'Leave the PC and bot on until Thursday 4 PM ET', why: 'The bot sends the next keep-alive by itself.' }), k7: { names: all, before, act: true } },
    { date: '2027-01-04', what: "Only if Thursday's trades were missed: bot on before 3:15 PM ET", why: 'Then it is the last of the 7 days.', k7: { names: all, before, if: "Thursday's trades were missed" } }, row('2027-01-05')].filter(Boolean);
  const F = { ...FX, 'business/goals.json': { ...FX['business/goals.json'], week }, 'pc_off.json': { days: ['2026-12-26', '2026-12-27'] }, 'nq/week_review.json': { weeks: [{ clock: N5.map(([name, d]) => ({ name, last_fill: `2026-12-${d - 7}`, hard: `2026-12-${d}`, on: true })) }] } };
  const ASK = ['What do I need to do today', 'Good morning', 'Brief me', 'is anything due today', 'what should I do today?', 'hey jarvis', 'when do I have to start the bot'];
  const lead = async (iso, want, live) => { const J = jarvis(F, Date.parse(iso + ':00-05:00'), live); await J.ready; for (const q of ASK) { const r = await J.ask(q); said.push(r); const two = r.text.replace(/^(Good morning|Hey)\. /, '').split('\n').slice(0, 2).join(' '); check(`e. ${iso} "${q}" leads with it`, want.every((w) => two.includes(w)) && !/Nothing (for the bots|is due)/.test(r.text) && r.src === 'now', r.text); } return J; };
  await lead('2026-12-27T20:00', ['2 accounts need a trade tomorrow, Mon Dec 28: ATLAS 25K and Rapid EOD 25K.', 'The PC is off. Have the bot on before 3:15 PM ET tomorrow.']);
  await lead('2026-12-28T11:00', ['2 accounts need a trade today: ATLAS 25K and Rapid EOD 25K.', 'The PC is off. Have the bot on before 3:15 PM ET.']);
  await lead('2026-12-28T15:30', ['2 accounts need a trade today', 'right now: the trades stop at 3:48 PM ET']);
  await lead('2026-12-28T17:00', ['Check 2 accounts in the MFFU app', '3 more need one tomorrow: have the bot on before 3:15 PM ET']);
  await lead('2026-12-29T10:00', ['3 accounts may need a trade today', "Only if Monday's trades were missed.", 'before 3:15 PM ET']);
  await lead('2026-12-31T15:00', ['5 accounts need a trade today', 'before 3:15 PM ET', 'Last day: Mon Jan 4.']);
  await lead('2027-01-04T10:00', ['5 accounts may need a trade today', "Only if Thursday's trades were missed.", 'before 3:15 PM ET']);
  // the PC's own post: the trades happened = no warning, and the rows of that day are gone; before the trade: the bot does it by itself
  const live = (iso, date, act) => ({ has: true, pc: { state: 'flat', age: 60, heardT: Date.parse(iso + ':00-05:00') / 1000 - 60 }, ops: { armed: { paused: 'Tue Jan 5', n: 5, of: 5 } }, accounts: [], trades: [], k7: { src: 'post', on: true, act, actN: 5, days: [{ date, n: 5, names: all }] } });
  const D = jarvis(F, Date.parse('2026-12-28T16:30:00-05:00'), live('2026-12-28T16:30', '2027-01-04', '2026-12-31')); await D.ready; const W = await D.now.world();
  check('e. Mon 4:30 PM, the PC reports the trades: the warning ends and Monday and Tuesday leave the plan', W.due === null && W.clock.map((c) => c.date).join() === '2027-01-04' && W.week.map((x) => x.date).join().startsWith('2026-12-31') && (await D.now.urgent('good morning')) === null, [W.due, W.clock, W.week.map((x) => x.date)]);
  const s1 = await D.ask('when do I have to start the bot'); said.push(s1); check('e. ... "when do I have to start the bot": it is on, and when it trades next', /The PC is on now/.test(s1.text) && /Thu Dec 31, 3:33 PM ET/.test(s1.text) && !/need a trade/.test(s1.text), s1.text);
  const T = jarvis(F, Date.parse('2026-12-31T15:00:00-05:00'), live('2026-12-31T15:00', '2027-01-04', '2026-12-31')); await T.ready; const s2 = await T.ask('what should I do today?');
  check('e. Thu 3 PM, the PC on: keep it on, the bot does it', s2.text.startsWith('The bot trades 5 accounts by itself today, 3:33 PM ET.\nLeave the PC and bot on until 4 PM ET.') && !/START|need a trade/.test(s2.text), s2.text);
  for (const [q, y] of [['good morning', 1], ['is anything due today', 1], ['brief me', 1], ['what do i need to do', 1], ['what should I do about the agency', 0], ['what do I do on monday', 0], ['how are my accounts', 0], ['when is my shift today', 0], ['any news today', 0], ['whats the weather today', 0]]) check(`e. "${q}" ${y ? 'asks' : 'does not ask'} what matters now`, N.asksToday(q) === !!y);
}

/* ------------------------------------------------------------------ d. hands off */
said.forEach((r) => { const t = [r.text, r.say].join('\n').split('\n').filter((l) => !OWN.test(l)).join('\n').replace(/I never arm a bot, change a size or place a trade[^.]*\./g, ''); check(`d. hands off: ${r.text.slice(0, 40)}`, !ACTION.test(t), (t.match(ACTION) || [])[0] + ' | ' + t); });
const BADS = ['At the PC, double-click START_BOT.bat and type your live phrase.', 'Bot down. Arm ATLAS on the Start page. It is flat.', 'You should raise the size to 3 contracts.', 'Then buy 2 MNQ at the open.', 'Place 1 MNQ by hand before 4 PM ET.', 'First, change your risk to 60%.', 'You can now arm it yourself.'];
for (const b of BADS) { const s = N.safe(b); check(`d. safe(): "${b}"`, s.includes(N.CLICK) && !ACTION.test(s), s); }
for (const g of ['I cannot arm it.', 'ATLAS is armed: 5/5 armed.', 'The bot places its own trades.', 'ATLAS: $1,158.90 of room. Next: Mon Dec 28.', 'The keep-alive trades 1 micro by itself.', 'Zlarior bought 2 MNQ at 28,074.75.', 'Raise your prices to $900 a site.', 'Do not place a trade by hand.'])
  check(`d. safe() leaves a plain line alone: "${g}"`, N.safe(g) === g, N.safe(g));
{
  const ai = { createBrain: () => ({ ask: async () => ({ text: 'Good idea. Type your live phrase on the PC and raise the size to 4 contracts. Rest today.', intent: 'smart', smart: true }), suggestions: () => [], briefing: async () => null, smart: { on: true, active: true, hasKey: true, provider: 'groq' } }) };
  const data = { getFacts: () => ({}), refresh: async () => null };
  const J = C.createJarvis({ storage: store, mods: { ...nullMods, answers: null, now: null, data, brain: ai } }); await J.ready;
  const r = await J.ask('what do you think about my week'); check('d. the AI brain is held to it too (its bad sentences become "Ask Claude for the next click.")', r.smart && r.text === 'Good idea. Ask Claude for the next click. Rest today.', r.text);
}
for (const f of fs.readdirSync(path.join(WEB, 'jarvis')).filter((x) => /^(now|chain|answers|fixit|deep-brain)\.js$/.test(x)).map((x) => 'jarvis/' + x).concat('renaissance/more.html')) {
  const code = fs.readFileSync(path.join(WEB, f), 'utf8').split('\n').filter((l) => !/const (PHRASE|ARM|SIZE|ORDER) =|^\s*(\/\/|\*|\/\*)/.test(l)).join('\n').replace(/\/\*[\s\S]*?\*\//g, '').replace(/([^:])\/\/ .*$/gm, '$1');
  check(`d. ${f}: no "START_BOT", "live phrase" or hand trade in its words`, !/START_BOT|type your (live )?phrase|MNQ by hand|micro by hand/.test(code), (code.match(/.{60}(START_BOT|type your (live )?phrase|MNQ by hand|micro by hand).{40}/) || [])[0]);
}
{ const s = C.splitSource('Zlarior 50K $5. (PC report 1 day ago: may be old)', ''), t = C.splitSource('Do this.\nSource: hub/steps.json (2026-11-20).', ''); check("d. a text's age note / source line moves to the card's source line", s[0] === 'Zlarior 50K $5.' && /1 day ago/.test(s[1]) && t[0] === 'Do this.' && t[1].startsWith('hub/steps.json'), [s, t]); }
// no line in JARVIS's own code tells him to place a trade himself or type the phrase (the guard words in now.js / fixit.js are patterns)
for (const f of fs.readdirSync(path.join(WEB, 'jarvis')).filter((x) => /\.js$/.test(x))) { const m = /[^\n]{0,40}(place (1 MNQ|one micro) by hand|type (the|your) phrase)[^\n]{0,40}/i.exec(fs.readFileSync(path.join(WEB, 'jarvis', f), 'utf8').replace(/^\s*(\/\/|\*|\/\*).*$/gm, '').replace(/\s\/\/ .*$/gm, '')); check(`d. ${f}: never tells him to place a trade or type the phrase`, !m, m && m[0]); }
console.log(`\n${pass}/${pass + fail} passed`);
process.exit(fail ? 1 : 0);
