// The JARVIS home screen's words (renaissance/jarvis-brief.js): the 20-second brief, the sentence over the rings, the three questions.
//   node tests/test_jarvis_brief.mjs   (~2 s, no network: the frozen files of tests/fixtures/jarvis30/dec24.json)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), WEB = path.join(HERE, '..', 'tools', 'web_public');
const imp = (p) => import(pathToFileURL(path.join(WEB, p)).href), B = await imp('renaissance/jarvis-brief.js'), N = await imp('jarvis/now.js');
const FILES = JSON.parse(fs.readFileSync(path.join(HERE, 'fixtures', 'jarvis30', 'dec24.json'), 'utf8'));
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + JSON.stringify(x).slice(0, 700)}`); };
const HANDS = /\bphrase\b|START_BOT|GO_LIVE|\bby hand\b|\bre-?arm\b|\barm (it|the|your|atlas)\b|place (a|1|one) |double-click|(raise|lower|change|double) the size/i;
const at = (iso) => Date.parse(iso), mk = (t, o = {}) => N.createNow({ get: async (p) => (o.files || FILES)[p] || null, live: async () => o.live || null, storage: { getItem: () => null }, now: () => t });
const see = async (t, o) => { const n = mk(t, o); return [await n.world(), await n.night(), n]; };

const T0 = at('2026-12-25T14:00:00Z');
{ const [W, G, n] = await see(T0), b = B.briefOf(W, G, null, ['Call the bank']), all = b.lines.map((l) => l.cap).join(' ');
  check('a. today: the pause, Monday, ATLAS $921, the tightest account $274, the planner', /paused until Tue Jan 5/.test(all) && /Mon Dec 28/.test(all) && /\$921/.test(all) && /Zlarior 25K #2: \$274/.test(all) && /Call the bank/.test(all), b);
  check('a. about 20 seconds: at most 56 words, 14 to 23 s', b.lines.reduce((s, l) => s + B.words(l.say), 0) <= B.LIMIT && b.secs >= 14 && b.secs <= 23, b.secs);
  check('a. it names its files and their age', /last report, Wed Dec 23/.test(b.from), b.from);
  check('a. spoken in words: "Monday, December 28", "number 2", no "ET"', b.lines.some((l) => /Monday, December 28/.test(l.say)) && b.lines.some((l) => /number 2/.test(l.say)) && !b.lines.some((l) => /\bET\b/.test(l.say)), b.lines.map((l) => l.say));
  const h = B.headOf(W, G, null); check('b. the sentence: nothing is due until Monday', h && h.line === 'Nothing is due until Monday.' && h.sub === '2 accounts need a trade by Mon Dec 28. Needs the bot on before 3:15 PM ET.', h);
  check('b. the clocks by day: 2 on Monday, 3 on Tuesday, never 5 on Monday', W.clock.map((c) => `${c.day} ${c.names.length}`).join() === 'Mon Dec 28 2,Tue Dec 29 3' && /2 accounts need a trade by Mon Dec 28\. Needs the bot on before 3:15 PM ET/.test(all), [W.clock, all]);
  const [W5] = await see(T0, { files: { ...FILES, 'nq/week_review.json': { weeks: [{ clock: [{ name: 'ATLAS 25K', hard: '2026-12-28', last_fill: '2026-12-21' }, { name: 'rapid2', hard: '2026-12-29', last_fill: '2026-12-22' }, { name: 'Zlarior 50K', hard: '2026-12-24', last_fill: '2026-12-17' }] }] } } }); check('b. the week file\'s own clocks win, by day, an old one is out, rapid2 by its name', JSON.stringify(W5.clock.map((c) => [c.day, c.names])) === '[["Mon Dec 28",["ATLAS 25K"]],["Tue Dec 29",["Rapid EOD 25K #2"]]]', W5.clock);
  const q = B.questionsOf(W, G, []); check('c. three questions, each with its reason', q.length === 3 && q.every((x) => x.q && x.why) && new Set(q.map((x) => x.q)).size === 3 && q.some((x) => /need a trade by Monday/.test(x.q)) && q.some((x) => /Zlarior 25K #2/.test(x.q)), q);
  const q2 = B.questionsOf(W, G, [q[0].q]); check('c. the deadline question says it is the BOT that must be on by 3:15', q.find((x) => /by Monday/.test(x.q)).why === 'Needs the bot on before 3:15 PM ET.', q); check('c. an asked one makes room for the next', !q2.some((x) => x.q === q[0].q) && q2.length === 3, q2);
  const every = q.concat(B.questionsOf(W, G, q.map((x) => x.q)));
  for (const x of every) { const id = N.match(x.q); const r = id ? await n.ask(x.q) : null; check(`c. "${x.q}": ${id ? 'answered from the files' : 'left to the next engine'}, no click that is Claude's`, id ? r && r.text.length > 10 && r.from && !HANDS.test(r.text) : /week|PC OK/.test(x.q), r); } }
// every hour from Dec 24 to Jan 8: never his hands, never longer than the limit, never an empty question
{ const say = []; let long = 0, few = 0, over = null, noon = null;
  for (let t = at('2026-12-24T05:00:00Z'); t < at('2027-01-08T05:00:00Z'); t += 6 * 3600e3) { const [W, G] = await see(t), b = B.briefOf(W, G, null, []), h = B.headOf(W, G, null), q = B.questionsOf(W, G, []);
    say.push(...(b ? b.lines.flatMap((l) => [l.cap, l.say]) : []), h ? h.line + ' ' + h.sub : '', ...q.flatMap((x) => [x.q, x.why])); if (b && b.lines.reduce((s, l) => s + B.words(l.say), 0) > B.LIMIT) long++; if (q.length !== 3) few++; if (W.today === '2026-12-28') { over = h; if (t === at('2026-12-28T17:00:00Z')) noon = h; } }
  check('d. 15 days, every 6 hours: never arm, start, size or place', !say.some((x) => HANDS.test(x)), say.find((x) => HANDS.test(x))); check('d. always short, always three questions', !long && !few, [long, few]);
  check('d. on the day itself it says so: who, until when (12-26: it said only "Today keeps your accounts alive.")', noon && noon.line === '2 accounts need a trade today.' && /PC is off\. Have the bot on before 3:15 PM ET\./.test(noon.sub) && !HANDS.test(noon.sub), noon);
  check('d. after 3:48 PM with no word from the PC: check those accounts, and who is next', over && over.line === 'Check 2 accounts in the MFFU app.' && /no word that they did/.test(over.sub) && !HANDS.test(over.sub), over); }
{ const [W, G] = await see(T0, { files: {} }); check('e. no files: no brief, no sentence (never a guess), still three questions', B.briefOf(W, G, null, []) === null && B.headOf(W, G, null) === null && B.questionsOf(W, G, []).length === 3, [W, G]); }
// f. the PC posts but the bot is stopped: its balances are the last report's (now.js), never "live"
{ const t = T0 / 1000, acc = (x) => ({ has: true, pc: { state: 'flat', age: 60, heardT: t - 60 }, ops: { armed: { paused: 'Tue Jan 5' } }, trades: [], accounts: [{ id: 'atlas', balance: 429, toGo: 921, room: 546, ...x }] });
  const [W, G] = await see(T0, { live: acc({ src: 'PC last report', srcT: 1798056694 }) }), b = B.briefOf(W, G, null, []); check('f. bot stopped, PC on: "the last report", with its date', W.fresh && !W.acct && /last report, Wed Dec 23/.test(b.from) && !/live/i.test(b.from), b);
  const [W2, G2] = await see(T0, { live: acc({ src: 'PC' }) }), b2 = B.briefOf(W2, G2, null, []); check('f. the PC\'s own balances: live, the pause said', W2.acct && b2.from === 'The PC, live' && /No open trade/.test(b2.lines[0].cap) && /Jan 5/.test(b2.lines[0].cap), b2); }
const page = fs.readFileSync(path.join(WEB, 'renaissance', 'more.html'), 'utf8'), js = ['jarvis-home.js', 'jarvis-rings.js', 'jarvis-brief.js'].map((f) => fs.readFileSync(path.join(WEB, 'renaissance', f), 'utf8')).join('\n');
check('g. the page: the hero, Brief me, the seven tools, no outside host in the new scripts, no innerHTML', /id="jview"/.test(page) && /id="brief"/.test(page) && ['hubs/brain.html', '../nq/orderflow.html', '../journal/', '../ledger/', '../kalshi/', 'night.html', 'claude.ai/artifact'].every((x) => page.includes(x)) && !/https?:\/\//.test(js) && !/innerHTML/.test(js));
console.log(`\n${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
