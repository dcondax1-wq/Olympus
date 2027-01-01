// JARVIS on every page: what a sentence asks of the page he is on (jarvis/anywhere-page.js). Pure, a second.   node tests/test_p0101_dash_any_lines.mjs
import * as P from '../tools/web_public/jarvis/anywhere-page.js';
import * as D from '../tools/web_public/jarvis/anywhere-do.js';
let bad = 0, n = 0; const eq = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { bad++; console.log(`[FAIL] ${name}\n   got ${g}\n   want ${w}`); } };
const act = (t) => { const w = P.want(t); if (!w) return '-'; const v = w.k === 'top' ? `${w.way > 0 ? '+' : '-'}${w.of || w.among}` : w.k === 'room' ? w.by : w.k === 'switch' ? `${w.on ? 'on' : 'off'} ${w.q}` : w.k === 'controls' ? w.of : w.k === 'no' ? w.verb : w.w || w.q; return w.k + (v === undefined ? '' : ':' + v); };
const LINES = `
where am I = where | which page is this = where | what page am I on = where | what room is this = where
when is this from = when | how old are these numbers = when | how fresh is this page = when | is this up to date = when | are these numbers live = when | is that from today = when | when was this updated = when | last updated = when | when are these numbers from = when
what does this page say = says | sum this up = says | what's the takeaway = says | give me the short version = says | what matters here = says | summarize this page = says | tldr = says | what is it telling me = says
what is the biggest number here = top:+number | what's the lowest number on this page = top:-number | which account has the least room = top:-room | which day was the worst = top:-day | what was the best trade = top:+trade | which month is the strongest = top:+month | what is the biggest loser here = top:-loser | show me the worst day = top:-day | the highest yield = top:+yield
how many negative days are there = count:negative days | how many trades do I have = count:trades | how many open bets = count:open bets | how many accounts are on this page = count:accounts
what does dark-pool index mean = mean:dark pool index | what does DIX stand for = mean:dix | define buffer = mean:buffer | what does this mean = -
show me the negative days = show:negative days | where is the payout line = show:payout line | go to the calendar part = show:calendar | find the payout rule on this page = show:payout rule | highlight the floor = show:floor | take me to the trades section = show:trades | point at the room = show:room | where does it say paused = show:paused | scroll down to the bills = show:bills
press more = press:more | tap the 5 day tab = press:5 day | click on weekday = press:weekday | hit the refresh button = press:refresh | open the filter = press:filter | switch to month = press:month | choose atlas = press:atlas
turn on sounds = switch:on sounds | turn the sounds off = switch:off sounds | disable haptics = switch:off haptics | switch on the battery saver = switch:on battery saver
search for gap = fill:gap | type roofers in the search box = fill:roofers | look here for VWAP = fill:vwap | search roofers = fill:roofers
the next dashboard = room:1 | next page = room:1 | show me another dashboard = room:1 | previous hub = room:-1 | go to the next hub = room:1 | what else is in this room = room:0 | what else is there = room:0 | what else do you have = room:0
go home = home | back to the overview = front | close that = shut | fold it up = shut | show me where = again | where is that = again | light it up = again
what can I press here = controls:buttons | what can I open here = controls:links | what buttons are there = controls:buttons | what can I change here = controls:switches
what is the newest entry = newest:entry | show me the latest alert = newest:alert | what was the last thing that happened = newest:thing
send the drafts = no:send | delete the first task = no:delete | request a payout = no:request
don't press that = - | never open it = - | stop = - | = -
who is the president = - | how old is the pope = - | tell me a joke = - | how are you = - | what should I do today = - | thanks = -
`;
const L = LINES.trim().split('\n').flatMap((l) => l.split(/ \| /)); for (const x of L) { const i = x.lastIndexOf('= '), q = x.slice(0, i).trim(); eq(q || '(nothing)', act(q), x.slice(i + 2).trim()); }
/* said loosely: put into the words his commands know; everything else is left as it was said */
for (const [a, b] of [['open the page about volatility', 'open the volatility page'], ['show me the dashboard about rates please', 'open the rates page'], ['take me to the one with the auctions', 'open the auctions page'], ['open everything', 'show details'], ['unfold all of it', 'show details'], ['is that bad for me', 'is that good or bad'], ['is this good for NQ?', 'is this good or bad'], ['should I worry about this', 'is this good or bad'], ['one back', 'previous page'], ['jarvis, next one please', 'next one'], ['what am I looking at here', 'what am I looking at here'], ['close the page about volatility', 'close the page about volatility'], ['open gamma', 'open gamma'], ['buy the page about gold', 'buy the page about gold'], ['lit this up', 'light this up']]) eq('loose: ' + a, P.easy(a), b);
/* the words fit: his words against what stands there */
for (const [q, t, yes] of [['5 day', '5D', 1], ['five day', '5-day', 1], ['one month', '1M', 1], ['costs', 'Fees', 1], ['open bets', 'Open bets', 1], ['10 year', '10-year yield', 1], ['5 day', '7-day calendar', 0], ['payout line', 'Order flow', 0], ['more', 'Same trade, many accounts', 0]]) eq(`fit: ${q} / ${t}`, P.fit(q, t) > .6, !!yes);
/* what he never presses, with any wording on the button */
for (const t of ['Arm the bot', 'Start bot', 'Buy 1 NQ', 'Send all', 'Delete goal', 'Request payout', 'Confirm', 'Approve draft', 'Pay now', 'Connect account', 'Publish', 'Reset everything', 'Close position', 'Sign out', 'Import backup', 'Mark as paid', 'Flatten']) eq('never pressed: ' + t, P.safeName(t), false);
for (const t of ['More', 'Weekday', '5D', 'Month', 'Show all', 'Filter', 'Which way it goes', 'History', 'Less', 'Next month']) eq('may be pressed: ' + t, P.safeName(t), true);
for (const [v, ok] of [['3M', false], ['12D', false], ['$3M', true], ['23.60', true], ['5', true]]) eq('a length of time is no number: ' + v, !P.spanOf(v), ok);
/* the value before this one, from the three shapes the files have */
const rows = { cols: ['d', 'gex', 'dix'], rows: [['2026-12-29', .5, .44], ['2026-12-30', .91, .441], ['2026-12-31', .79, .4335]] };
eq('a table with column names', P.lastTwo(rows, { value: '43.4%', n: 43.4, unit: '%', label: 'Dark-pool index', head: '' }, true), { was: .441, day: '2026-12-30', text: '44.1%' });
eq('newest first', P.lastTwo({ curve: [['2026-12-31', 4.98, 5.21], ['2026-12-30', 4.95, 5.17], ['2026-12-29', 4.9, 5.1]] }, { value: '5.21%', n: 5.21, unit: '%', label: '10-year', head: '' }, true), { was: 5.17, day: '2026-12-30', text: '5.17%' });
eq('a list of days', P.lastTwo({ days: [{ date: '2026-12-29', close: 1 }, { date: '2026-12-30', close: 28247.25 }, { date: '2026-12-31', close: 27979.25 }] }, { value: '27,979.25', n: 27979.25, unit: '', label: 'NQ close', head: '' }), { was: 28247.25, day: '2026-12-30', text: '28,247.25' });
eq('a number the file does not hold', P.lastTwo(rows, { value: '12.7%', n: 12.7, unit: '%', label: 'Room', head: '' }, true), null); eq('a single digit proves nothing', P.lastTwo({ rows: [['2026-12-29', 3], ['2026-12-30', 4], ['2026-12-31', 5]] }, { value: '5', n: 5, unit: '', label: 'Trades', head: '' }, true), null);
/* his old commands are heard as before, page sentences do not take them */
for (const q of ['scroll down', 'go back', 'bigger', 'light mode', 'read this page to me', 'undo that', 'never mind', 'explain this chart']) eq('still a command: ' + q, !!D.parse(q, {}), true);
console.log(`${n} checks, ${bad} failed`); process.exit(bad ? 1 : 0);
