/* The one line of an answer (tools/web_public/jarvis/short.js).   node tests/test_short.mjs */
import { shortOf, firstSentence, FULL } from '../tools/web_public/jarvis/short.js';
let n = 0, bad = 0; const is = (name, got, want) => { n++; const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${name}${ok ? '' : '\n   got  ' + JSON.stringify(got) + '\n   want ' + JSON.stringify(want)}`); }, line = (t) => shortOf(t).line;
is('a short answer stands whole, with nothing behind it', shortOf('It is 6:30 PM ET on Thursday, December 31.'), { line: 'It is 6:30 PM ET on Thursday, December 31.', more: false });
is('the first sentence, the rest behind it', shortOf('5 accounts: 1 funded, 4 evals. The 50K has $1,159 of room.'), { line: '5 accounts: 1 funded, 4 evals.', more: true });
is('money and hours do not end a sentence', firstSentence('You are up $240.50 at 9:30 a.m. Eastern today. Nice work.'), 'You are up $240.50 at 9:30 a.m. Eastern today.');
is('"Yes." takes the next short one with it', line('Yes. ATLAS is funded. The rest is detail.'), 'Yes. ATLAS is funded.');
is('a long list ends at the colon and says it goes on', line('3 open, none with a date for today: Turn the PC and the bot back on; Send the market data; Turn on phone alerts.'), '3 open, none with a date for today…');
is('a condition is never cut away', line('You can request the payout now, but only if the account stays above the floor until the request has been approved.'), 'You can request the payout now, but only if the account stays above the floor until the request has been approved.');
is('"unless" neither', line('That trade is allowed on the funded account, unless the news comes out in the next ten minutes or so.'), 'That trade is allowed on the funded account, unless the news comes out in the next ten minutes or so.');
is('"not" neither', line('The rule is the end of the day balance of the account, not the highest point that it reached during the session.'), 'The rule is the end of the day balance of the account, not the highest point that it reached during the session.');
is('a condition after two commas neither', line('You can request it today, it is ready, but only if the account stays above the floor until Friday evening.'), 'You can request it today, it is ready, but only if the account stays above the floor until Friday evening.');
is('a condition in the next sentence comes along', line('You can request the payout. But only after five winning days. The minimum is $250.'), 'You can request the payout. But only after five winning days.');
is('lines: the first one, its colon goes', shortOf('Your three things:\nCall the shop\nSend the email'), { line: 'Your three things', more: true });
is('no words, no line', shortOf('  '), { line: '', more: false });
const long = line('word '.repeat(80)); is('never longer than the limit', long.length <= FULL + 1 && long.endsWith('…'), true);
is('his own name does not end a sentence', firstSentence('J.A.R.V.I.S. Is awake and listening now. Ask me.').length > 14, true);
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
