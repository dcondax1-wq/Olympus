// Sums in words (KNOW, 2027-01-02): every figure here was worked out apart from the code. node tests/night0102/know_sums.mjs
import { createSums, payment, grows } from '../../tools/web_public/jarvis/extra/sums.js';
let n = 0, bad = 0; const ok = (c, what, got) => { n++; if (!c) { bad++; console.log('FAIL', what, '->', got); } };
const talk = (L) => { const S = createSums({ now: () => Date.parse('2027-01-02T12:00:00') }); for (const [q, want] of L) { const r = S.hear(q), t = r && r.text; ok(want === null ? !r : !!r && want.test(t), q, t); if (r) S.note(q, r); } };
// thread: one sum builds on the one before
talk([['whats 15% of 2400 and then split that by 3', /^120 each/], ['and if it was 20 percent', /^160 each/], ['add 50', /^210\b/]]);
talk([['i work 9 to 5 with a 30 minute lunch 5 days a week at 20 an hour how much is that', /\$750\b/]]);
talk([['i make 20 an hour how much is that a year', /\$41,600/]]);
talk([['200 minus 15%', /^170\b/], ['how much is 200 a week for a year', /\$10,400/]]);
talk([['tip on 80 dollars', /\$16 tip/]]); talk([['price went from 80 to 60 how much percent is that', /25%/]]); talk([['whats 2+2', /^4\b/]]);
talk([['whats 15% of 2400 then split by 3', /^120 each/], ['and after another 10%', /^108\. .*132/], ['then times 12', /^1,296/]]);
// told, ordered, his desk, a date, a phone number: never a sum
for (const q of ['i spent 40 on gas', 'make it 20', 'set a timer for 10 minutes', 'what is 3 nq contracts times 20', 'how many states are there', 'what happened in 1984', 'remind me at 5', '555-1234', '12/25/2026', 'should i buy 2 or 3', '', '   ', '????', 'x'.repeat(5000)]) talk([[q, null]]);
ok(Math.abs(payment(300000, 6.5, 360) - 1896.2) < 0.1, 'mortgage payment', payment(300000, 6.5, 360)); ok(Math.abs(grows(0, 500, 7, 240) - 260463.33) < 0.1, 'savings', grows(0, 500, 7, 240));
console.log(`${n - bad}/${n} sums`); process.exit(bad ? 1 : 0);
