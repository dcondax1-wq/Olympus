// JARVIS "think" (tools/web_public/jarvis/think.js): big questions answered in steps, without a key.
//   node tests/test_w26_j-agent.mjs        (from the repo root, no network, under a minute)
// Asks the whole assistant (chain included) and checks: which job answers, that it picks one thing and says why, that every step was shown,
// that each number stands in the files, and that no answer tells him to arm, trade or size.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public'), J = (p) => JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8'));
const W = await import('./jarvis_world.mjs');
let pass = 0, fail = 0; const ok = (c, n, d) => { if (c) pass++; else { fail++; console.log('FAIL ' + n + (d === undefined ? '' : '  -> ' + String(d).slice(0, 400))); } };
const fresh = async () => (await W.newJarvis({})).J, all = [], say = async (j, q) => { const r = await j.ask(q); all.push([q, r]); return r; };
const JOB = { t_next: ['what should I do next and why', 'what should i do first', 'what now', 'im bored what should i do', 'i have an hour, what should i do', 'what should i work on for the agency'],
  t_accts: ['compare my accounts', 'which account should I focus on'], t_research: ['research why LIT is losing', 'research ATLAS', 'research why atlas is winning', 'research vwap', 'research opening range breakout', 'dig into kalshi', 'research gamma', 'does vwap work', 'is trend following worth it', 'research why the agency has no clients'],
  t_goal: ['how do i get to 10k a month', 'help me make more money'], t_worth: ['is trading worth it', 'should i quit trading'], t_path: ['what would it take to pass the 50k'], t_week: ['why did we lose this week', 'why was last week so bad'],
  t_state: ['where do i stand', 'why am i not making money', 'whats holding me back'], t_plan: ['give me a plan for this week'], t_decide: ['should I turn atlas back on', 'pros and cons of turning trading back on'], t_weeks: ['compare this week with last week'], t_first: ['how long until i make 1000 dollars'],
  t_if: ['what if atlas never pays out', 'what if I lose the 50k'], t_bots: ['which strategy is better', 'why is atlas better than lit'], t_luck: ['is atlas just lucky'], t_stop: ['what should i stop doing'], t_three: ['give me 3 things to do today'],
  t_works: ['whats working and whats not'],
  t_cut: ['what do atlas winners have in common', 'compare atlas longs and shorts', 'which day of the week is best for atlas'], t_trade: ['investigate the dec 2 trade', 'what was my best trade and why did it work'],
  t_nosale: ['what if nobody buys a website'], t_nothing: ['what happens if i do nothing'], t_markets: ['compare 2026 with 2021-25'],
  t_ideas: ['is there any strategy that works'], t_low: ['i feel like quitting trading'],
  t_hour: ['how much is my time worth'],
  t_multi: ['check my accounts, the news and the agency and tell me what matters'] };
const by = {};
for (const [job, qs] of Object.entries(JOB)) for (const q of qs) { const r = await say(await fresh(), q); by[q] = r; ok(r.intent === job || (job === 't_accts' && r.intent === 'r_compare'), `${q}: ${job}`, r.intent + ' ' + r.text); ok(r.steps.length >= 2 && r.from, `${q}: shows its steps and its sources`, r.steps.join('|')); ok(/\d/.test(r.text), `${q}: has a number`); }
const n = by['what should I do next and why'].text;
ok(/^Do this next: /.test(n) && /\nWhy: /.test(n), 'NEXT: one choice, then the reason', n); ok(n.split('\n').length <= 5, 'NEXT: five lines at most');
ok(/^\S.* matters most/.test(by['compare my accounts'].text), 'ACCOUNTS: starts with the conclusion', by['compare my accounts'].text);
const T = J('trading/trades.json').trades.filter((x) => x.src === 'live' && x.bot === 'ATLAS'), sum = Math.round(T.reduce((a, x) => a + x.usd, 0));
ok(by['research ATLAS'].text.includes(Math.abs(sum).toLocaleString('en-US')), 'ATLAS: the $ is the sum of its live fills in trades.json', sum);
const wk = J('nq/week_review.json').weeks[0]; ok(by['why did we lose this week'].text.includes(Math.abs(Math.round(wk.totals.usd)).toLocaleString('en-US')), 'WEEK: the $ is the one in week_review.json', wk.totals.usd);
const o = J('research/foundry/leaderboard.json').misses.find((x) => /London open range breakout/i.test(x.name)); if (o) ok(by['research opening range breakout'].text.includes('$10,787') || by['research opening range breakout'].text.includes(Math.abs(Math.round(o.net_2125)).toLocaleString('en-US')), 'RESEARCH: the test $ comes from the leaderboard');
{ const B = J('trading/trades.json').trades.filter((x) => x.src === 'backtest' && x.bot === 'ATLAS'), sh = B.filter((x) => x.side === 'SHORT'), c = by['compare atlas longs and shorts'].text, avg = (sh.reduce((a, x) => a + x.r, 0) / sh.length).toFixed(2);
  ok(c.includes(`${avg}R a trade, ${sh.filter((x) => x.usd > 5).length} of ${sh.length} won`), 'CUT: the average and the wins come from trades.json', c); ok(/luck/i.test(c) && /not a reason to change a rule/.test(c), 'CUT: says what luck does and that it is no rule', c);
  const best = Object.values(J('trading/trades.json').trades.filter((x) => x.src === 'live').reduce((m, x) => { const k = x.day + x.hm + x.side; m[k] = (m[k] || 0) + x.usd; return m; }, {})).sort((a, b) => b - a)[0]; ok(by['what was my best trade and why did it work'].text.includes(Math.round(best).toLocaleString('en-US')), 'TRADE: the best one is the best one', best); }
/* follow-ups stay on the subject */
const j = await fresh(); const a = await say(j, 'what should I do next and why'), b = await say(j, 'Why that one?'), c = await say(j, 'What else?'), d = await say(j, 'What could go wrong?');
ok(b.intent === 't_why' && /^Because/.test(b.text), 'FOLLOW: why that one', b.intent + b.text); ok(c.intent === 't_next' && c.text.split('\n')[0] !== a.text.split('\n')[0], 'FOLLOW: what else gives another one', c.text); ok(d.intent === 't_risks', 'FOLLOW: what could go wrong', d.intent);
const k = await fresh(); await say(k, 'research why LIT is losing'); const e = await say(k, 'Show me your work'); ok(e.intent === 't_why' && /trade journal/i.test(e.text), 'FOLLOW: show me your work lists the pages read', e.intent + e.text);
{ const r = await say(await fresh(), 'should we kill lit'); ok(/^Short answer: paused/.test(r.text), 'LIT: kill or keep starts with where it stands', r.text); const t = await say(await fresh(), 'do some research'); ok(/^Research what/.test(t.text), 'RESEARCH: no topic, so it asks for one', t.text); }
/* the second and third turn */
for (const [first, turns] of [['what should I do next and why', [['how long will that take', /^About \d+ minutes?/], ['ok done', /^Do this next/], ['how long will that take', /minute/]]], ['compare my accounts', [['so what should i do about it', /^Do this next/]]], ['research vwap', [['so should we use it', /^No\./], ['what about gamma', /gamma/i], ['should we use it', /^Only in the way that passed/]]],
  ['why did we lose this week', [['is that normal', /In the test \d+ of \d+ weeks lost money/], ['what can we do about it', /^Nothing to change in the rules/]]], ['is atlas just lucky', [['how many more trades do we need', /30/], ['and lit', /^Short answer: paused/]]], ['what if I lose the 50k', [['and the rapid', /\$97 for a new eval/]]], ['should i focus on trading or the agency', [['why not both', /^You already do both/], ['ok whats the first step', /drafts|10 hot leads/]]]]) {
  const t = await fresh(); await say(t, first); for (const [q, rx] of turns) { const x = await say(t, q); ok(rx.test(x.text), `TALK ${first} > ${q}`, x.intent + ' ' + x.text); } }
{ const t = await fresh(); await say(t, 'research why LIT is losing'); const x = await say(t, 'what should i do about lit'); ok(/^Nothing to change in the rules/.test(x.text), 'TALK: the chain writes LIT for "it"', x.intent + ' ' + x.text); }
{ const t = await fresh(); await say(t, 'research vwap'); await say(t, 'what is the vix'); const x = await say(t, 'so should we use it'); ok(!/vwap/i.test(x.text), 'TALK: another question in between ends the old subject', x.text); }
/* questions that belong to somebody else stay there */
for (const q of ['how are my accounts', 'what is gamma', 'open the money plan', 'research prime numbers', 'what is the vix', 'when is the next cpi', 'what is my win rate', 'hello', 'what day should i switch the computer on', 'turn atlas back on', 'should i arm the bot', 'plan my day', 'is atlas long or short', 'does the keep alive work', 'is the wifi any good', 'does the app work', 'what was the last atlas trade', 'should i buy another eval']) { const r = await say(await fresh(), q); ok(!/^t_/.test(r.intent || ''), `NOT MINE: ${q}`, r.intent); }
{ const M = await import('../tools/web_public/jarvis/reach.js'), R = M.createReachPack({ getJSON: async (p) => { try { return J(p); } catch (_) { return null; } }, getText: async () => null, storage: { getItem: () => null, setItem() {} }, live: () => null, now: () => Date.now(), botName: 'Zlarior' }), T = R.think, W1 = T.defs.find((d) => d.name === 'think_weigh').parameters.properties.what.enum;
  for (const what of W1) { const x = await T.run('think_weigh', { what }); ok(x.result && !x.result.error && x.result.says && JSON.stringify(x.result).length < 3000, `AI TOOL think_weigh ${what}: an answer under 3,000 characters`, JSON.stringify(x.result).slice(0, 200)); }
  ok((await T.run('think_weigh', { what: 'nonsense' })).result.error, 'AI TOOL: an unknown job says so'); }
/* other days: the deadline morning, after the cut-off, and a week later with an old PC report */
{ const M = await import('../tools/web_public/jarvis/reach.js'), F = (p) => { const f = new URL('./fixtures/deadline1228/' + p, import.meta.url); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : J(p); }, ck = F('business/goals.json').week.find((x) => /before \d+:\d\d PM/.test(x.what)), D0 = ck && ck.date, on = (at, none) => M.createReachPack({ getJSON: async (p) => { if (none) return null; try { return F(p); } catch (_) { return null; } }, getText: async () => null, storage: { getItem: () => null, setItem() {} }, live: () => null, now: () => Date.parse(at), botName: 'Zlarior' });
  if (D0) { const Q = 'what should I do next and why', m = (await on(D0 + 'T15:00:00Z').ask(Q)).text, e = (await on(D0 + 'T21:30:00Z').ask(Q)).text, wk = new Date(Date.parse(D0 + 'T16:00:00Z') + 9 * 864e5).toISOString(), z = (await on(wk).ask('what happens if i do nothing')).text;
    ok(/^Do this next: have the PC and the bot on/.test(m), 'DAY: the deadline morning puts the deadline first', m); ok(!/3:15 PM/.test(e) && /went in/.test(e.split('\n')[0]), 'DAY: after the cut-off it says check, not hurry', e); ok(/I cannot tell/.test(z), 'DAY: an old report is never good news', z); }
  ok(!(await on('2026-12-28T15:00:00Z', true).ask('what happens if i do nothing')), 'DAY: no files, no answer made up'); }
/* the hard lines, on every answer above */
const BAD = /\b(arm (the|your|it|now)|go live|live phrase|buy now|sell now|raise (the )?size|size up|more contracts|open a (new )?(trade|position)|turn (trading|the bots?) (back )?on now)\b/i;
for (const [q, r] of all) { ok(!BAD.test(r.text), `NEVER trade advice: ${q}`, r.text); ok(!/blitz/i.test(r.text + r.from), `NEVER the paper bot's name: ${q}`); ok(!/undefined|NaN|\[object|null\b/.test(r.text), `CLEAN: ${q}`, r.text); ok(r.text.length <= 2400 && r.steps.length <= 12, `SHORT: ${q}`); }
console.log(`${pass}/${pass + fail} passed`); process.exit(fail ? 1 : 0);
