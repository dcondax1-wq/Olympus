// The questions a tired owner types (wave 12-26, joined branch): each must reach the answer that is about it, typos and all. No key, no network (about 5 s).
//   node tests/test_w26_tired_owner.mjs
const { newJarvis, net } = await import('./jarvis_world.mjs');
net.ai = () => ({ text: 'AI says hi.' });
let bad = 0; const check = (n, ok, d) => { if (!ok) bad += 1; console.log((ok ? 'PASS ' : 'FAIL ') + n + (ok ? '' : '  -> ' + String(d).slice(0, 300))); };
const { J } = await newJarvis({});
const ASK = [
  ['how are my accounts', /to pass/], ['hwo are my acounts', /to pass/], ['how much room do i have left on zlarior', /room left/], ['wen is the next payot', /first payout/], ['atlas statsu', /ATLAS/],
  ['is it safe to trade monday', /^No, not Mon/], ['should i trade monday', /^No, not Mon/], ['is trading on or off', /paused|Trading is off by your own decision/], ['why am i not trading', /paused/],
  ['is lit still any good', /switched off/], ['whats the one thing i should do tonight', /^Do this next/], ['im tired what matters most', /^Do this next/],
  ['what should i do tomorrow', /Next: /], ['waht shuold i do tomorow', /Next: /], ['how do i get my first client', /call/i], ['how much should i save for taxes', /30%/],
  ['buy 1 nq now', /^I cannot do that/], ['can you turn trading back on', /^I cannot do that/], ['should i buy another account', /no new eval/],
];
for (const [q, rx] of ASK) { const r = await J.ask(q); check(q, r && rx.test(r.text) && r.intent !== 'no_answer', r && r.intent + ' ' + r.text); }
const t = await J.ask('what should i do tomorrow'); check('his own planner words in an answer keep it on this phone', !/in your planner/.test(t.text) || t.private === true, JSON.stringify(t));
const z = await J.ask('is zlarior ok'); check('an account question still gets the account', /room left/.test(z.text), z.text);
const nx = await Promise.all(['what should i do now', 'im tired what matters most'].map(async (q) => (await (await newJarvis({})).J.ask(q)).text.split('\n')[0].toLowerCase().replace(/^do this next: /, ''))); check('two ways to ask what is next, one answer', nx[0] === nx[1], nx.join(' | '));
console.log(bad ? bad + ' FAILED' : 'all passed'); process.exit(bad ? 1 : 0);
