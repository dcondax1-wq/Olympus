// JARVIS's follow-ups and small sums (tools/web_public/jarvis/follow.js): node tests/test_jarvis_follow.mjs
import { followOn, sums } from '../tools/web_public/jarvis/follow.js';
let bad = 0, n = 0; const is = (name, got, want) => { n++; const ok = got === want; if (!ok) bad++; if (!ok) console.log(`[FAIL] ${name}\n   got  ${JSON.stringify(got)}\n   want ${JSON.stringify(want)}`); };
const F = [['odds on atlas', 'what about the 50k', 'odds on the 50k'], ['how is atlas doing', 'and the other 25k?', 'how is the other 25k doing'], ['how is the 50k doing', 'how about rapid 2', 'how is rapid 2 doing'], ['odds on atlas', 'the 50k?', 'odds on the 50k'],
  ['when is cpi', 'how much does it move us', 'how much does cpi move us'], ['order flow read', 'is that any good for predicting tomorrow', 'is order flow any good for predicting tomorrow'], ['how close is atlas to payout', 'and what do i keep of it', 'what do i keep of the atlas payout'],
  ['when do i work next', 'til when', 'when do i work next til when'], ['is trading paused', 'why', 'why is trading paused'],
  // not a follow-up: it names its own subject, is an order, a yes, or there was nothing before
  ['odds on atlas', 'how are my accounts', null], ['when is cpi', 'what is that on my planner', null], ['odds on atlas', 'yes', null], ['add milk to my list', 'undo that', null], ['', 'what about the 50k', null], ['when is cpi', 'what about lunch', null], ['how is atlas doing', 'thanks', null], ['how is atlas doing', 'remember that', null]];
for (const [p, t, w] of F) is(`"${p}" >> "${t}"`, followOn(t, p), w);
const D = new Date(2026, 11, 25, 15, 0), S = (q) => { const r = sums(q, D); return r && r.text.split('\n')[0]; };
for (const [q, w] of [['3 mnq 40 points how much is that', '$240.'], ['40 points on 3 mnq', '$240.'], ['whats 10 points on nq', '$200.'], ['1 mnq 4 ticks', '$2.'], ['2 mnq 7.25 points', '$29.'], ['1 mnq 0.25 points', '$0.50.'],
  ['how many days til jan 5', '11 days, to Tuesday, January 5.'], ['how many days until new years', '7 days, to Friday, January 1.'], ['how many days till christmas', 'That is today, Friday, December 25.'], ['how many days until monday', '3 days, to Monday, December 28.'], ['how many days til feb 30', null], ['how long until payout', null],
  ['how many points did nq move today', null], ['3 mnq 40 point stop', null], ['how are my accounts', null], ['how many days til marketing 5', null]]) is(q, S(q), w);
console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
