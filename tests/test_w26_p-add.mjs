/* PLANNER ADD, the pure core (p-add, wave 12-26): sentences, lists, calendar files. No browser, no network, a fixed clock in New York time.
 *   node tests/test_w26_p-add.mjs            (a few seconds)
 * 1 sentences: each one with everything it must give · 2 a superset of parseQuick: every phrase it knew gives the same task ·
 * 3 the clock: midnight, Dec 31 -> Jan 1, the two clock changes · 4 lists · 5 .ics in · 6 .ics out and back · 7 saving */
process.env.TZ = 'America/New_York';
import fs from 'fs'; import os from 'os'; import path from 'path'; import { fileURLToPath, pathToFileURL } from 'url';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public', 'renaissance'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'padd-'));
const load = (f, n) => { fs.copyFileSync(path.join(R, f), path.join(tmp, n)); return import(pathToFileURL(path.join(tmp, n)).href); };
const C = await load('plancore.js', 'c.mjs'), { makeCore } = await load('plx/add-core.js', 'a.mjs'), X = makeCore(C);
let ok = 0; const bad = []; const T = (n, c, i) => { if (c) ok++; else bad.push(n + (i === undefined ? '' : '  -> ' + JSON.stringify(i))); };
const SAT = '2026-12-26', at = (d, hm) => { const [y, m, x] = d.split('-').map(Number), [h, i] = hm.split(':').map(Number); return new Date(y, m - 1, x, h, i).getTime(); };
const P = (s, d = SAT, hm = '17:00', o = {}) => X.parse(s, d, C.toMin(hm), { ms: at(d, hm), ...o });
/* a compact picture of an entry: text | day | time | min | repeat | extras */
const pic = (p) => [p.text, p.due, p.time, p.est || '', C.recurWords(p.recur), [p.kind !== 'task' ? p.kind : '', p.prio ? 'P' + p.prio : '', p.dept, p.energy, p.status === 'someday' ? 'someday' : '', p.until ? 'until ' + p.until : '', p.remind ? 'rem ' + p.remind : '', p.who ? 'who ' + p.who : '', p.checklist.join('+'), p.tags.map((t) => '#' + t).join(''), p.note ? 'note ' + p.note : ''].filter(Boolean).join(' ')].join(' | ').replace(/( \| )+$/, '');

/* ---- 1. sentences, on Saturday 2026-12-26, 17:00 */
const SENT = `
call mom tomorrow 3pm 20 min every Friday => call mom | 2026-12-27 | 15:00 | 20 | Every Fri
call Joe fri 3pm 30m !1 => call Joe | 2027-01-01 | 15:00 | 30 |  | P1
call Joe fri => call Joe | 2027-01-01
gym in 20 min => gym | 2026-12-26 | 17:20
gym in 20 min for 45 min => gym | 2026-12-26 | 17:20 | 45
call back in an hour => call back | 2026-12-26 | 18:00
call back in an hour and a half => call back | 2026-12-26 | 18:30
check the oven in half an hour => check the oven | 2026-12-26 | 17:30
move the car in 2 hours => move the car | 2026-12-26 | 19:00
move the car in 2.5 hours => move the car | 2026-12-26 | 19:30
move the car in 1 hour and 10 minutes => move the car | 2026-12-26 | 18:10
take the pill in 8 hours => take the pill | 2026-12-27 | 01:00
stretch 15 minutes from now => stretch | 2026-12-26 | 17:15
stretch in a quarter of an hour => stretch | 2026-12-26 | 17:15
dentist appointment tuesday 2pm remind me 30 min before => dentist appointment | 2026-12-29 | 14:00 |  |  | event rem 30
flight monday 7am with a reminder 2 hours before => flight | 2026-12-28 | 07:00 |  |  | event rem 60
lunch with Sam next friday at noon => lunch with Sam | 2027-01-01 | 12:00 |  |  | event
send report next friday => send report | 2027-01-01
send report this friday => send report | 2027-01-01
send report this coming friday => send report | 2027-01-01
send report friday after next => send report | 2027-01-08
send report friday week => send report | 2027-01-08
visit grandma a week from monday => visit grandma | 2027-01-04
visit grandma a week from tomorrow => visit grandma | 2027-01-03
send report friday morning => send report | 2027-01-01 | 09:00
send report tomorrow afternoon => send report | 2026-12-27 | 14:00
send report tomorrow evening => send report | 2026-12-27 | 19:00
movie saturday night => movie | 2027-01-02 | 20:00 |  |  | event
clean the desk this evening => clean the desk | 2026-12-26 | 19:00
wash the car in the morning => wash the car | 2026-12-27 | 09:00
call the bank first thing tomorrow => call the bank | 2026-12-27 | 08:00
wake up at 7 in the morning => wake up | 2026-12-27 | 07:00
practice at 8 in the evening => practice | 2026-12-26 | 20:00
dinner at 7 at night => dinner | 2026-12-26 | 19:00 |  |  | event
read at 9:30 at night => read | 2026-12-26 | 21:30
morning walk tomorrow => morning walk | 2026-12-27
run every morning => run | 2026-12-27 | 09:00 |  | Every day
take meds every night => take meds | 2026-12-26 | 20:00 |  | Every day
journal every evening => journal | 2026-12-26 | 19:00 |  | Every day
plan every monday morning => plan | 2026-12-28 | 09:00 |  | Every Mon
pay rent on the 1st of every month => pay rent | 2027-01-01 |  |  | Every month
pay rent every month on the 1st => pay rent | 2027-01-01 |  |  | Every month
pay rent monthly on the 1st => pay rent | 2027-01-01 |  |  | Every month
pay rent every 1st => pay rent | 2027-01-01 |  |  | Every month
pay card every 28th of the month => pay card | 2026-12-28 |  |  | Every month
review stats every other friday => review stats | 2027-01-01 |  |  | Every 2 weeks on Fri
review stats every 2 weeks on friday => review stats | 2027-01-01 |  |  | Every 2 weeks on Fri
team lunch biweekly on tuesday => team lunch | 2026-12-29 |  |  | Every 2 weeks on Tue
clean filters every other month => clean filters | 2026-12-26 |  |  | Every 2 months
file taxes every quarter => file taxes | 2026-12-26 |  |  | Every 3 months
pay quarterly taxes jan 15 => pay quarterly taxes | 2027-01-15
renew domain every january 5 => renew domain | 2027-01-05 |  |  | Every year
renew domain annually => renew domain | 2026-12-26 |  |  | Every year
change sheets once a week => change sheets | 2026-12-26 |  |  | Every Sat
yoga on tuesdays and thursdays at 6pm => yoga | 2026-12-29 | 18:00 |  | Every Tue, Thu
yoga tuesdays at 6pm => yoga | 2026-12-29 | 18:00 |  | Every Tue
yoga each tuesday 6pm => yoga | 2026-12-29 | 18:00 |  | Every Tue
gym every mon/wed/fri 7am => gym | 2026-12-28 | 07:00 |  | Every Mon, Wed, Fri
standup every mon to fri 9am 15 min => standup | 2026-12-28 | 09:00 | 15 | Every weekday
water plants every weekend => water plants | 2026-12-26 |  |  | Every Sun, Sat
drink water each day => drink water | 2026-12-26 |  |  | Every day
stretch every three days => stretch | 2026-12-26 |  |  | Every 3 days
team sync every monday 10-11am until march => team sync | 2026-12-28 | 10:00 | 60 | Every Mon | event until 2027-03-31
class every tuesday 6pm for 6 weeks => class | 2026-12-29 | 18:00 |  | Every Tue | event until 2027-02-08
class every tuesday 6pm for 4 times => class | 2026-12-29 | 18:00 |  | Every Tue | event until 2027-01-19
class every tuesday 6pm until jan 31 => class | 2026-12-29 | 18:00 |  | Every Tue | event until 2027-01-31
wait until march to buy => wait until march to buy
pack for the trip: passport, charger, tickets tomorrow 5pm => pack for the trip | 2026-12-27 | 17:00 |  |  | passport+charger+tickets
groceries tomorrow: milk, eggs and bread => groceries | 2026-12-27 |  |  |  | milk+eggs+bread
read: the long article => read: the long article
waiting on Sam for logo files => logo files |  |  |  |  | waiting who Sam
waiting for logo files from Harbor by friday => logo files | 2027-01-01 |  |  |  | waiting who Harbor
win: finished the first demo => finished the first demo |  |  |  |  | win
goal: 3 proposals out => 3 proposals out |  |  |  |  | goal
priority: land the first client => land the first client |  |  |  |  | priority
event: walk with Ana sunday 4pm => walk with Ana | 2026-12-27 | 16:00 |  |  | event
task: meeting notes tomorrow 9am => meeting notes | 2026-12-27 | 09:00
meeting with Lee mon 14:30 => meeting with Lee | 2026-12-28 | 14:30 |  |  | event
meeting notes => meeting notes
party 10pm-1am saturday => party | 2027-01-02 | 22:00 | 180 |  | event
meet between 3 and 5pm tomorrow => meet | 2026-12-27 | 15:00 | 120
work from 9 to 5 monday => work | 2026-12-28 | 09:00 | 480
study from 11am to 1pm tomorrow => study | 2026-12-27 | 11:00 | 120
study 14:00-15:30 tomorrow => study | 2026-12-27 | 14:00 | 90
three thirty pm call the bank => call the bank | 2026-12-27 | 15:30
call the bank at three tomorrow => call the bank | 2026-12-27 | 15:00
call the bank at five thirty tomorrow => call the bank | 2026-12-27 | 17:30
practice for twenty minutes tomorrow => practice | 2026-12-27 |  | 20
call at half past four tomorrow => call | 2026-12-27 | 16:30
quarter to six call dad => call dad | 2026-12-26 | 17:45
quarter past nine am tomorrow call dad => call dad | 2026-12-27 | 09:15
call dad 3 o'clock tomorrow => call dad | 2026-12-27 | 15:00
call dad 3 p m tomorrow => call dad | 2026-12-27 | 15:00
call dad 3.30pm tomorrow => call dad | 2026-12-27 | 15:30
call dad 3p tomorrow => call dad | 2026-12-27 | 15:00
call dad at 1530 tomorrow => call dad | 2026-12-27 | 15:30
call dad at 930 tomorrow => call dad | 2026-12-27 | 09:30
call dad at 17 tomorrow => call dad | 2026-12-27 | 17:00
call dad 17:45 => call dad | 2026-12-26 | 17:45
call dad 12am tomorrow => call dad | 2026-12-27 | 00:00
call dad 12pm tomorrow => call dad | 2026-12-27 | 12:00
call dad at 25 tomorrow => call dad at 25 | 2026-12-27
renew passport on the 15th => renew passport | 2027-01-15
renew passport by the 30th => renew passport | 2026-12-30
renew passport on the 31st => renew passport | 2026-12-31
meet on the 5th floor tomorrow => meet on the 5th floor | 2026-12-27
taxes jan 15 2027 => taxes | 2027-01-15
taxes January 15th, 2027 => taxes | 2027-01-15
taxes 15 jan 2027 => taxes | 2027-01-15
taxes 1/15 => taxes | 2027-01-15
taxes 1/15/27 => taxes | 2027-01-15
taxes 2027-01-15 => taxes | 2027-01-15
taxes 15.01.2027 => taxes | 2027-01-15
taxes feb 30 => taxes feb 30
first monday of january plan the quarter => plan the quarter | 2027-01-04
pay the crew on the last friday of the month => pay the crew
buy gifts by valentine's day => buy gifts | 2027-02-14
ship on new year's day => ship | 2027-01-01
fireworks on new year's eve 11pm => fireworks | 2026-12-31 | 23:00
christmas thank you cards => christmas thank you cards
send invoice end of month => send invoice | 2026-12-31
send invoice end of next month => send invoice | 2027-01-31
send invoice eom => send invoice | 2026-12-31
close the books end of the year => close the books | 2026-12-31
finish by end of day => finish | 2026-12-26
start running next year => start running | 2027-01-01
clean car next weekend => clean car | 2027-01-02
trip in 2 weeks => trip | 2027-01-09
trip in a couple of weeks => trip | 2027-01-09
check in 3 days from now => check in | 2026-12-29
urgent: fix the site => fix the site |  |  |  |  | P1
fix the site asap => fix the site | 2026-12-26 |  |  |  | P1
tidy photos low priority => tidy photos |  |  |  |  | P3
write proposal low energy 45 min #business => write proposal |  |  | 45 |  | business low #business
deep write tomorrow high focus 2h => deep write | 2026-12-27 |  | 120 |  | high
pay phone area money => pay phone |  |  |  |  | money
remind me to call the vet tomorrow at 9 => call the vet | 2026-12-27 | 09:00
i need to call the vet tomorrow => call the vet | 2026-12-27
remember the milk => remember the milk
edit film tomorrow half an hour => edit film | 2026-12-27 |  | 30
edit film tomorrow 1h30 => edit film | 2026-12-27 |  | 90
edit film for 2 and a half hours => edit film |  |  | 150
edit film about 40 min => edit film |  |  | 40
edit film 1 hour and 15 minutes => edit film |  |  | 75
read "The Monday Club" tomorrow => read "The Monday Club" | 2026-12-27
call Ana tomorrow // ask about the trip => call Ana | 2026-12-27 |  |  |  | note ask about the trip
idea for the blog someday => idea for the blog |  |  |  |  | someday
buy sun cream => buy sun cream
sat down with the plan => sat down with the plan
read chapters 2-3 tomorrow => read chapters 2-3 | 2026-12-27
do 20 pushups => do 20 pushups
buy 3 apples => buy 3 apples
email the 2027 plan => email the 2027 plan
call may about march => call may about march
CALL MOM TOMORROW 3PM => CALL MOM | 2026-12-27 | 15:00
clean the kitchen tonight at 9 => clean the kitchen | 2026-12-26 | 21:00
dinner tonight 8:30 => dinner | 2026-12-26 | 20:30 |  |  | event
gym at 6 tomorrow morning => gym | 2026-12-27 | 06:00
meditate every morning at 6:30 => meditate | 2026-12-27 | 06:30 |  | Every day
submit timesheet every 2nd friday => submit timesheet | 2027-01-01 |  |  | Every 2 weeks on Fri
project review the first friday of every month 10am => project review | 2027-01-01 | 10:00 |  |  | event
weekly review every sunday 6pm => weekly review | 2026-12-27 | 18:00 |  | Every Sun
study mon, wed and fri at 6pm => study | 2026-12-28 | 18:00 |  | Every Mon, Wed, Fri
study mon wed fri 6pm => study | 2026-12-28 | 18:00 |  | Every Mon, Wed, Fri
vacation jan 10 to jan 15 => vacation | 2027-01-10 |  |  | Every day | event until 2027-01-15
vacation dec 30 - jan 3 => vacation | 2026-12-30 |  |  | Every day | event until 2027-01-03
vacation jan 10-15 => vacation | 2027-01-10 |  |  | Every day | event until 2027-01-15
dentist jan 7 at 2:30 pm for an hour => dentist | 2027-01-07 | 14:30 | 60 |  | event
prepare for monday meeting => prepare for meeting | 2026-12-28
by friday send the W2 => send the W2 | 2027-01-01
9am standup => standup | 2026-12-27 | 09:00
pay 1,200 rent on jan 1 => pay 1,200 rent | 2027-01-01
check in with Lee tomorrow 4pm => check in with Lee | 2026-12-27 | 16:00
check in tomorrow => check in | 2026-12-27
  call   mom    tomorrow   => call mom | 2026-12-27
call mom tommorow => call mom | 2026-12-27
tomorrow => tomorrow | 2026-12-27
llamar a mamá tomorrow 5pm => llamar a mamá | 2026-12-27 | 17:00
<b>hi</b> tomorrow => <b>hi</b> | 2026-12-27`.trim().split('\n').map((l) => l.split(' => '));
const LAST_FRI = { 'pay the crew on the last friday of the month': 'pay the crew | 2026-12-25' };
for (const [s, w] of SENT) { const g = pic(P(s)), want = LAST_FRI[s] || w; T(`sentence "${s}"`, g === want, { got: g, want }); }

/* ---- 2. a superset of parseQuick */
const OLD = ['call Joe tomorrow 3pm 30m #mercury !1', 'send the Q1 plan friday 10am !1', 'gym every monday and thursday 6pm 1h', 'pay rent every month on jan 1', 'write 2h', 'write for 45 minutes', 'read 1h 30m', 'sync 2-3pm tomorrow', 'sync 14:00-15:00 friday',
  'call at 3', 'call at 11', 'lunch noon', 'sleep midnight', 'plan 2027-01-15', 'plan 1/15', 'plan jan 15', 'plan 15 january', 'plan in 3 days', 'plan in a week', 'plan in 2 months', 'plan today', 'plan tonight', 'plan eod', 'plan tmrw', 'plan day after tomorrow', 'plan next week',
  'plan next month', 'plan this weekend', 'plan eow', 'plan on fri', 'plan next mon', 'plan by thursday', 'plan this tuesday', 'plan every day', 'plan every other day', 'plan every weekday 8am', 'plan daily', 'plan weekly', 'plan monthly', 'plan yearly', 'plan every 3 weeks', 'plan every 2 weeks',
  'plan every other week', 'plan someday', 'plan @home @phone', 'plan +harbor tomorrow', 'plan p2', 'plan !!', 'plan !!!', 'chapters 2-3', 'sun cream', 'sat down', 'plan every sat', 'gym every day 7am', 'plan #money #deep', 'finish the 3pm report', 'email 5 clients', 'plan every fri tomorrow', '', '   ', 'x'];
for (const s of OLD) for (const [d, hm] of [[SAT, '17:00'], ['2026-12-31', '23:50'], ['2027-03-14', '01:30'], ['2028-02-29', '08:00']]) {
  const a = C.parseQuick(s, d, C.toMin(hm), { status: 'inbox' }), b = P(s, d, hm), k = Object.keys(a).filter((f) => JSON.stringify(a[f]) !== JSON.stringify(b[f])); T(`same as before: "${s}" on ${d} ${hm}`, !k.length, k.map((f) => [f, a[f], b[f]]));
}
/* ---- 3. the clock */
const day = (s, d, hm) => { const p = P(s, d, hm); return `${p.due} ${p.time}`.trim(); };
for (const [s, d, hm, w] of [['x in 20 min', '2026-12-31', '23:50', '2027-01-01 00:10'], ['x tomorrow', '2026-12-31', '23:50', '2027-01-01'], ['x next month', '2026-12-31', '12:00', '2027-01-01'], ['x next week', '2026-12-31', '12:00', '2027-01-04'], ['x on the 31st', '2027-02-01', '12:00', '2027-03-31'],
  ['x on the 1st', '2026-12-31', '12:00', '2027-01-01'], ['x end of month', '2027-02-03', '12:00', '2027-02-28'], ['x end of month', '2028-02-03', '12:00', '2028-02-29'], ['x feb 29', '2027-01-02', '12:00', ''], ['x friday', '2026-12-31', '12:00', '2027-01-01'], ['x next friday', '2026-12-31', '12:00', '2027-01-08'],
  ['x this friday', '2027-01-01', '09:00', '2027-01-01'], ['x friday', '2027-01-01', '09:00', '2027-01-08'], ['x by christmas', '2026-12-26', '12:00', '2027-12-25'], ['x at 9am', '2026-12-31', '10:00', '2027-01-01 09:00'], ['x every morning', '2026-12-31', '10:00', '2027-01-01 09:00'],
  /* clocks go forward 2027-03-14 02:00 -> 03:00, back 2027-11-07 02:00 -> 01:00 */
  ['x in 1 hour', '2027-03-14', '01:30', '2027-03-14 03:30'], ['x in 20 min', '2027-03-14', '01:50', '2027-03-14 03:10'], ['x in 2 hours', '2027-11-07', '00:30', '2027-11-07 01:30'], ['x in 3 hours', '2027-11-06', '23:30', '2027-11-07 01:30'], ['x tomorrow 9am', '2027-03-13', '22:00', '2027-03-14 09:00'], ['x in 2 days', '2027-03-13', '23:30', '2027-03-15'], ['x in 2 days', '2027-11-06', '23:30', '2027-11-08']])
  T(`clock "${s}" at ${d} ${hm}`, day(s, d, hm) === w, { got: day(s, d, hm), want: w });
T('putting a phrase back into the title', X.phraseOf('read the monday report tomorrow', 'due', SAT, 1020) !== null && P('may the 4th tomorrow', SAT, '17:00', { keep: ['tomorrow'] }).text === 'may the 4th tomorrow' && X.phraseOf('call mom tomorrow 3pm 20 min', 'est', SAT, 1020) === '20 min' && X.phraseOf('call mom tomorrow 3pm 20 min', 'time', SAT, 1020) === '3pm');
T('no sentence breaks it', (() => { const w = ['at', 'every', '3pm', 'friday', 'in', '20', 'min', 'until', 'march', ':', ',', '"', '//', '#', '!', '(', '\\', '$1', '\uE0000\uE001', 'waiting on', 'of', 'the', '31st', 'a', 'week', 'from', '-', '10pm-1am', '<img src=x onerror=1>', '99:99', '32nd']; let r = 7; for (let i = 0; i < 4000; i++) { let s = ''; for (let k = 0; k < 9; k++) { r = (r * 1103515245 + 12345) & 0x7fffffff; s += w[(r >> 8) % w.length] + ' '; } const p = P(s); if ((p.due && !C.validDay(p.due)) || (p.time && !C.hmOk(p.time)) || !p.text || p.text.length > 200) { console.log('broke on', s, p); return false; } if (p.kind === 'event') X.eventsOf(p, SAT); } return true; })());
const t0 = Date.now(); P('a '.repeat(150)); P('every monday and '.repeat(20)); P('1:'.repeat(150)); X.readList('- a: b, c\n'.repeat(4000), SAT, 1020); T('long nonsense is read quickly', Date.now() - t0 < 1500, Date.now() - t0);

/* ---- 4. lists */
const L = X.readList('Monday:\n- send the invoice 10am 15 min\n* gym 6pm 1h\n\n## Tuesday\n1. call the bank !1\n    - ask about the fee\n    [x] new card\n2) lunch with Ana thursday\n[x] old thing\nInbox:\nbuy milk\nMoney:\npay card on the 5th\n---\nbuy milk', SAT, 1020, { ms: at(SAT, '17:00'), tasks: [{ text: 'Gym', due: '2026-12-28', done: false }] });
const LR = L.rows.map((r) => [r.p.text, r.p.due, r.p.time, r.on, r.p.checklist.length, r.p.dept]);
T('a pasted week', JSON.stringify(LR) === JSON.stringify([['send the invoice', '2026-12-28', '10:00', true, 0, ''], ['gym', '2026-12-28', '18:00', false, 0, ''], ['call the bank', '2026-12-29', '', true, 2, ''], ['lunch with Ana', '2026-12-31', '', true, 0, ''], ['old thing', '2026-12-29', '', false, 0, ''], ['buy milk', '', '', true, 0, ''], ['pay card', '2027-01-05', '', true, 0, 'money'], ['buy milk', '', '', false, 0, 'money']]), LR);
T('a list headed with today\'s weekday is about today', X.readList('Saturday:\n- laundry\nSunday\n- rest', SAT, 1020).rows.map((r) => r.p.due).join() === '2026-12-26,2026-12-27');
T('one line with commas is a list', X.readList('milk, eggs, bread and butter', SAT, 1020).rows.length === 3);
T('a plain sentence stays one', X.readList('call mom tomorrow 3pm', SAT, 1020).rows.length === 1);
T('200 lines at most', (() => { const r = X.readList(Array.from({ length: 300 }, (_, i) => 'thing ' + i).join('\n'), SAT, 1020); return r.rows.length === 200 && r.skipped === 100; })());
T('templates count from the day they start', (() => { const t = X.STARTERS.find((s) => s.id === 's-client'), r = X.readList(t.lines, '2026-12-30', null).rows.map((x) => x.p.due); return r.join() === ',2026-12-31,2027-01-02,2027-01-03,2027-01-09'; })(), X.readList(X.STARTERS[1].lines, '2026-12-30', null).rows.map((x) => x.p.due));

{ const sp = (t) => X.splitSaid(t).join(' / ');
  for (const [t, w] of [['call mom tomorrow at 3, then buy milk and then pay rent friday', 'call mom tomorrow at 3 / buy milk / pay rent friday'], ['Call mom. Buy the milk. Pay rent friday', 'Call mom / Buy the milk / Pay rent friday'], ['call mom; buy milk', 'call mom / buy milk'], ['call mom tomorrow 3pm', ''], ['email Mrs. Smith tomorrow', ''], ['now and then', ''], ['meet at 3 p.m. Friday', '']]) T(`said in one breath: "${t}"`, sp(t) === w, sp(t)); }
{ const q = X.readLine('call Joe fri 3pm', SAT, 1020, { status: 'inbox' }), v = X.readLine('waiting on Sam for logos', SAT, 1020, { status: 'inbox' }), d = X.readLine('dinner with Sam friday 7pm', SAT, 1020, {}); T('the small fields read the same way and always give a task', q.text === 'call Joe' && q.due === '2027-01-01' && v.text === 'waiting on Sam for logos' && d.due === '2027-01-01' && C.makeTask(X.readLine('pack: a b, c d', SAT, 1020, {}), 1).checklist.length === 2, [q, v.text]); }

/* ---- 5. calendar files in */
const ics = (...ev) => ['BEGIN:VCALENDAR', 'VERSION:2.0', ...ev.flatMap((e) => ['BEGIN:VEVENT', ...e, 'END:VEVENT']), 'END:VCALENDAR'].join('\r\n'), I = (...ev) => X.readIcs(ics(...ev), SAT, {}), flat = (r) => r.rows.flatMap((x) => (x.all || [null]).map((e) => ({ ...x, e, day: e ? e.day : x.day }))), row = (r) => flat(r).map((x) => [x.title, x.day, x.e ? x.e.start : x.p.time, x.e ? x.e.end : '', x.e ? x.e.repeat : '', x.e ? x.e.until : '', x.on].join(' ').replace(/ +/g, ' '));
const is = (n, r, w) => T('ics ' + n, JSON.stringify(row(r)) === JSON.stringify(w), row(r));
is('UTC to New York', I(['SUMMARY:Call', 'DTSTART:20270107T190000Z', 'DTEND:20270107T200000Z']), ['Call 2027-01-07 14:00 15:00 none true']);
is('UTC in summer, over midnight', I(['SUMMARY:Call', 'DTSTART:20270707T030000Z', 'DTEND:20270707T040000Z']), ['Call 2027-07-06 23:00 23:59 none true']);
is('another zone', I(['SUMMARY:Call', 'DTSTART;TZID=America/Los_Angeles:20270104T093000', 'DURATION:PT45M']), ['Call 2027-01-04 12:30 13:15 none true']);
is('a Windows zone name in quotes', I(['SUMMARY:Call', 'DTSTART;TZID="Pacific Standard Time":20270104T093000', 'DTEND;TZID="Pacific Standard Time":20270104T100000']), ['Call 2027-01-04 12:30 13:00 none true']);
is('the weekday moves with the zone', I(['SUMMARY:Tokyo', 'DTSTART;TZID=Asia/Tokyo:20270105T080000', 'DTEND;TZID=Asia/Tokyo:20270105T090000', 'RRULE:FREQ=WEEKLY;BYDAY=TU']), ['Tokyo 2027-01-04 18:00 19:00 weekly true']);
is('two weekdays are two weekly events', I(['SUMMARY:Class', 'DTSTART:20270104T090000', 'DTEND:20270104T100000', 'RRULE:FREQ=WEEKLY;BYDAY=MO,WE;UNTIL=20270301T000000Z']), ['Class 2027-01-04 09:00 10:00 weekly 2027-02-28 true', 'Class 2027-01-06 09:00 10:00 weekly 2027-02-28 true']);
is('weekdays, daily with a count', I(['SUMMARY:Work', 'DTSTART:20270104T090000', 'RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR'], ['SUMMARY:Pills', 'DTSTART:20270105T080000', 'RRULE:FREQ=DAILY;COUNT=5']), ['Work 2027-01-04 09:00 weekdays true', 'Pills 2027-01-05 08:00 daily 2027-01-09 true']);
is('an all-day trip', I(['SUMMARY:Trip', 'DTSTART;VALUE=DATE:20270110', 'DTEND;VALUE=DATE:20270113']), ['Trip 2027-01-10 daily 2027-01-12 true']);
is('one all-day event', I(['SUMMARY:Birthday', 'DTSTART;VALUE=DATE:20270110', 'DTEND;VALUE=DATE:20270111', 'RRULE:FREQ=YEARLY']), ['Birthday 2027-01-10 yearly true']);
is('past ones are not picked', I(['SUMMARY:Old', 'DTSTART:20250110T100000']), ['Old 2025-01-10 10:00 none false']);
is('cancelled ones are left out', X.readIcs(ics(['SUMMARY:A', 'STATUS:CANCELLED', 'DTSTART:20270110T100000'], ['SUMMARY:B', 'DTSTART:20270110T100000']), SAT), ['B 2027-01-10 10:00 none true']);
{ const r = I(['SUMMARY:Board', 'DTSTART:20261208T190000', 'DTEND:20261208T200000', 'RRULE:FREQ=MONTHLY;BYDAY=2TU']); T('ics the second Tuesday becomes single days', r.rows.length === 1 && r.rows[0].all.length === 24 && r.rows[0].all[0].day === '2027-01-12' && r.rows[0].all[1].day === '2027-02-09' && r.rows[0].all.every((x) => C.dow(x.day) === 2), r.rows.slice(0, 3).map((x) => x.day)); }
const days = (e, a, b) => C.expand([].concat(e), a, b).map((x) => x.occ.slice(2)).join(' ');
{ const r = I(['SUMMARY:Pay', 'DTSTART;VALUE=DATE:20270131', 'RRULE:FREQ=MONTHLY']); T('ics the 31st: one monthly event, no month is lost', r.rows[0].all.length === 1 && days(r.rows[0].all, SAT, '2027-05-01') === '27-01-31 27-02-28 27-03-31 27-04-30', r.rows[0].all); }
{ const r = I(['SUMMARY:Pay', 'DTSTART;VALUE=DATE:20270228', 'RRULE:FREQ=MONTHLY;BYMONTHDAY=-1']); T('ics the last day of every month, from February', days(r.rows[0].all, SAT, '2027-05-01') === '27-02-28 27-03-31 27-04-30', r.rows[0].all.length); }
{ const r = I(['SUMMARY:Pay', 'DTSTART;VALUE=DATE:20270131', 'RRULE:FREQ=MONTHLY;COUNT=3']); T('ics the 31st three times', days(r.rows[0].all, SAT, '2028-01-01') === '27-01-31 27-02-28 27-03-31', r.rows[0].all); }

const eq = (n, a, b) => T(n, a === b, a);
/* ---- the last day of a short month (plancore occursOn) */
{ const E = (o) => C.normEvent({ id: 'm', title: 'Rent', start: '09:00', remind: 15, ...o }), m = (day, o) => E({ day, repeat: 'monthly', ...o }), y = (day) => E({ day, repeat: 'yearly' });
  eq('monthly 31', days(m('2026-12-31'), '2026-12-01', '2027-07-01'), '26-12-31 27-01-31 27-02-28 27-03-31 27-04-30 27-05-31 27-06-30');
  eq('monthly 30', days(m('2027-01-30'), '2027-01-01', '2027-04-30'), '27-01-30 27-02-28 27-03-30 27-04-30'); eq('monthly 29, a leap year', days(m('2027-12-29'), '2027-12-01', '2028-03-31'), '27-12-29 28-01-29 28-02-29 28-03-29');
  eq('monthly 28 stays the 28th', days(m('2027-01-28'), '2027-01-01', '2027-03-31'), '27-01-28 27-02-28 27-03-28'); eq('monthly from Feb 28 stays the 28th', days(m('2027-02-28'), '2027-02-01', '2027-04-30'), '27-02-28 27-03-28 27-04-28');
  eq('yearly Feb 29', ['2028', '2029', '2030', '2031', '2032'].map((v) => days(y('2028-02-29'), v + '-01-01', v + '-12-31')).join(' '), '28-02-29 29-02-28 30-02-28 31-02-28 32-02-29'); eq('yearly Aug 31', days(y('2026-08-31'), '2027-08-01', '2027-09-30'), '27-08-31');
  eq('until and a skipped day', days(m('2026-12-31', { until: '2027-04-30', ex: ['2027-02-28'] }), '2026-12-01', '2027-07-01'), '26-12-31 27-01-31 27-03-31 27-04-30');
  T('every month once, for 28 years, each of 28 to 31', [28, 29, 30, 31].every((d) => { const e = m(`2027-01-${d}`); for (let i = 0; i < 336; i++) { const a = C.addMonths('2027-01-01', i), l = C.expand([e], a, C.addDays(C.addMonths(a, 1), -1)); if (l.length !== 1 || l[0].occ !== C.addMonths('2027-01-01', i, d)) return false; } return true; }));
  const n = E({ id: 'n', day: '2027-03-02', start: '10:00' }); eq('moved for one date only', days([m('2026-12-31', { ex: ['2027-02-28'] }), n], '2027-01-01', '2027-03-31'), '27-01-31 27-03-02 27-03-31');
  T('the reminder comes on the last day', C.dueReminders([m('2026-12-31')], [], at('2027-02-28', '08:40'), at('2027-02-28', '08:50'), (d, t) => at(d, t)).length === 1);
  const old = { v: 2, events: [{ id: 'o1', title: 'Pay', cal: 'work', day: '2026-01-31', start: '', end: '', repeat: 'monthly', until: '', ex: ['2026-03-31'], remind: 0, loc: '', note: '', color: '', after: '' }] }, a = C.normState(old), b = C.normState(JSON.parse(JSON.stringify(a)));
  T('an old save opens unchanged', Object.keys(a.events[0]).length === Object.keys(old.events[0]).length && Object.entries(old.events[0]).every(([k, v]) => JSON.stringify(a.events[0][k]) === JSON.stringify(v)) && JSON.stringify(a.events) === JSON.stringify(b.events), a.events);
  const st3 = C.normState({ events: [m('2026-12-31', { ex: ['2027-02-28'] }), { ...y('2028-02-29'), id: 'y' }, { ...m('2027-01-30'), id: 'a30', title: 'B' }, { ...m('2027-01-29'), id: 'a29', title: 'C', until: '2027-06-29' }] });
  for (const tz of ['America/New_York', '']) { const w = X.writeIcs(st3, C.normTasks([{ id: 'k', text: 'Card', due: '2027-01-31', recur: { f: 'month', n: 1, dom: 31 } }, { id: 'k2', text: 'Card 2', due: '2027-02-28', recur: { f: 'month', n: 1, dom: 31 } }]), { from: SAT, to: '', tasks: true, tz, ms: 0 }), r = X.readIcs(w.text, SAT, {});
    T('out: the file says the last day ' + tz, /RRULE:FREQ=MONTHLY;BYMONTHDAY=28,29,30,31;BYSETPOS=-1/.test(w.text) && /RRULE:FREQ=MONTHLY;BYMONTHDAY=28,29,30;BYSETPOS=-1/.test(w.text) && /RRULE:FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=28,29;BYSETPOS=-1/.test(w.text));
    eq('out and back: 29 to 31 and Feb 29 ' + tz, C.expand(r.rows.flatMap((x) => x.all).filter((e) => !/^Card/.test(e.title)), SAT, '2027-12-31').map((e) => e.occ + e.title).sort().join(), C.expand(st3.events, SAT, '2027-12-31').map((e) => e.occ + e.title).sort().join());
    eq('out and back: a task due the 28th that belongs to the 31st ' + tz, days(r.rows.filter((x) => x.title === 'Card 2').flatMap((x) => x.all), SAT, '2027-05-31'), '27-02-28 27-03-31 27-04-30 27-05-31'); } }

{ const q = (s, d) => { const p = X.parse(s, d, 600, {}); return `${p.text} ${p.due} ${p.recur.dom} / ${days(X.eventsOf(p, d), C.addDays(d, -40), C.addMonths(d, 3)) + (p.recur.f === 'year' ? ' ' + days(X.eventsOf(p, d), '2028-01-01', '2028-12-31') : '')}`; };
  eq('"every month on the 31st" said in February: this month is not lost', q('pay card every month on the 31st', '2027-02-01'), 'pay card 2027-02-28 31 / 27-02-28 27-03-31 27-04-30');
  eq('"every year on feb 29" said in 2027', q('pay card every year on feb 29', '2027-01-02'), 'pay card 2027-02-28 29 / 27-02-28 28-02-29'); }

/* ---- the small add fields and JARVIS: parseQuick itself reads what the Add box reads */
{ const Q = (s, d = SAT, n = 1020, o = { status: 'inbox' }) => { const r = C.parseQuick(s, d, n, o); return [r.text, r.due, r.time, r.est || ''].join(' | '); };
  for (const [s, w] of [['call Joe fri 3pm', 'call Joe | 2027-01-01 | 15:00 | '], ['call Joe 3pm fri', 'call Joe | 2027-01-01 | 15:00 | '], ['call Joe fri', 'call Joe | 2027-01-01 |  | '], ['gym mon 7am 1h', 'gym | 2026-12-28 | 07:00 | 60'], ['call Joe thurs, 3pm', 'call Joe | 2026-12-31 | 15:00 | '],
    ['call Joe in 20 min', 'call Joe | 2026-12-26 | 17:20 | '], ['call Joe in an hour', 'call Joe | 2026-12-26 | 18:00 | '], ['call Joe in an hour and a half', 'call Joe | 2026-12-26 | 18:30 | '], ['call Joe in half an hour for 10 min', 'call Joe | 2026-12-26 | 17:30 | 10'], ['call Joe 45 minutes from now', 'call Joe | 2026-12-26 | 17:45 | '], ['call Joe in 8 hours', 'call Joe | 2026-12-27 | 01:00 | '],
    ['call Joe tonight at 9', 'call Joe | 2026-12-26 | 21:00 | '], ['tonight 8:30 call Joe', 'call Joe | 2026-12-26 | 20:30 | '], ['call Joe at 9 pm tonight', 'call Joe | 2026-12-26 | 21:00 | '], ['call Joe tonight', 'call Joe | 2026-12-26 | 20:00 | '],
    ['check in tomorrow', 'check in | 2026-12-27 |  | '], ['check in tomorrow 4pm', 'check in | 2026-12-27 | 16:00 | '], ['log in tonight at 9', 'log in | 2026-12-26 | 21:00 | '], ['stop by tomorrow', 'stop by | 2026-12-27 |  | '], ['check in 20 min', 'check | 2026-12-26 | 17:20 | '], ['move on monday', 'move | 2026-12-28 |  | '],
    ['sun cream', 'sun cream |  |  | '], ['sat down', 'sat down |  |  | '], ['read 20 min', 'read |  |  | 20'], ['wed the ideas', 'wed the ideas |  |  | '], ['gym every other fri 3pm', 'gym every other fri | 2026-12-27 | 15:00 | '], ['on fri 9am review', 'review | 2027-01-01 | 09:00 | ']]) { eq('parseQuick: ' + s, Q(s), w); if (!/every other/.test(s)) { const p = X.parse(s, SAT, 1020, { status: 'inbox' }); eq('Add box, the same: ' + s, [p.text, p.due, p.time, p.est || ''].join(' | '), w); } }
  eq('parseQuick: the exact now, over midnight', Q('call Joe in 20 min', SAT, 1430, { ms: at(SAT, '23:50') }), 'call Joe | 2026-12-27 | 00:10 | ');
  eq('parseQuick: the clock change', Q('call Joe in 2 hours', '2027-03-14', 90, { ms: at('2027-03-14', '01:30') }), 'call Joe | 2027-03-14 | 04:30 | ');
  { const real = Date.now; Date.now = () => at(SAT, '17:00'); eq('parseQuick without a minute (JARVIS) uses the phone\'s clock', Q('call Joe in 20 min', SAT, null), 'call Joe | 2026-12-26 | 17:20 | '); eq('... and on another day\'s add field', Q('call Joe in 20 min', '2026-12-30', 0), 'call Joe | 2026-12-26 | 17:20 | '); Date.now = real; }
}
{ const r = I(['UID:a', 'SUMMARY:Sync', 'DTSTART:20270104T090000', 'DTEND:20270104T093000', 'RRULE:FREQ=WEEKLY', 'EXDATE:20270111T090000'], ['UID:a', 'RECURRENCE-ID:20270118T090000', 'SUMMARY:Sync moved', 'DTSTART:20270119T100000', 'DTEND:20270119T103000']); const e = r.rows.find((x) => x.title === 'Sync').e; T('ics a skipped day and a moved day', !C.occursOn(e, '2027-01-11') && !C.occursOn(e, '2027-01-18') && C.occursOn(e, '2027-01-25') && r.rows.some((x) => x.title === 'Sync moved' && x.day === '2027-01-19')); }
{ const r = I(['SUMMARY:Late <b>show</b>\\, part 2', 'DTSTART:20270104T220000', 'DTEND:20270105T010000', 'LOCATION:Hall\\; door 2', 'DESCRIPTION:<p>Bring</p> ID\\nand cash', ' only', 'BEGIN:VALARM', 'TRIGGER:-PT20M', 'DESCRIPTION:not mine', 'END:VALARM']), x = r.rows[0]; T('ics text is plain text, folded lines join, the alarm is the nearest one', x.title === 'Late show, part 2' && x.e.end === '23:59' && /midnight/.test(x.note) && x.e.loc === 'Hall; door 2' && x.e.note === 'Bring\n ID\nand cashonly' && [15, 30].includes(x.e.remind), x); }
T('ics already in the plan is not picked', X.readIcs(ics(['SUMMARY:Gym', 'DTSTART:20270104T070000']), SAT, { events: [{ title: 'gym', day: '2027-01-04', start: '07:00' }] }).rows[0].on === false);
T('ics too big, not a calendar, empty', !X.readIcs('BEGIN:VCALENDAR' + 'x'.repeat(X.LIMITS.icsBytes), SAT).ok && !X.readIcs('hello', SAT).ok && !X.readIcs('', SAT).ok && !X.readIcs('BEGIN:VCALENDAR\nEND:VCALENDAR', SAT).ok);
T('ics 3,000 events: a bounded list, fast', (() => { const a = Date.now(), r = X.readIcs(ics(...Array.from({ length: 3000 }, (_, i) => ['SUMMARY:E' + i, 'DTSTART:20270110T100000Z', 'RRULE:FREQ=DAILY;INTERVAL=3'])), SAT); return r.rows.length === X.LIMITS.icsRows && r.cut > 0 && Date.now() - a < 6000; })());
T('ics nonsense does not throw', ['BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:99999999\nEND:VEVENT\nEND:VCALENDAR', 'BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY\nDTSTART;TZID=Mars/Base:20270101T100000\nRRULE:FREQ=HOURLY;INTERVAL=-4;COUNT=1e99\nEND:VEVENT', 'BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20270101T100000\nRRULE:;;=;FREQ=MONTHLY;BYDAY=9XX\nEND:VEVENT\n'].every((t) => { try { return Array.isArray(X.readIcs(t, SAT).rows); } catch (e) { console.log(e); return false; } }));

/* ---- 6. out, and back in: the same plan */
const st = C.normState({ events: [{ id: 'e1', title: 'Gym, early; "A"', cal: 'fitness', day: '2026-12-28', start: '07:00', end: '08:00', repeat: 'weekdays', ex: ['2027-01-01'], remind: 15 }, { id: 'e2', title: 'Plan the week', day: '2027-01-03', start: '18:00', end: '18:45', repeat: 'weekly', until: '2027-04-25' },
  { id: 'e3', title: 'Trip ' + 'é'.repeat(90), day: '2027-01-10', start: '', repeat: 'none', loc: 'Rome', note: 'line 1\nline 2' }, { id: 'e4', title: 'Gone', day: '2026-01-10', start: '10:00' }, { id: 'e5', title: 'Every 2nd Monday', day: '2027-03-08', start: '09:00', end: '09:30', repeat: 'biweekly' }] });
const tk = C.normTasks([{ id: 't1', text: 'Call mom', due: '2027-01-02', time: '15:00', est: 20, recur: { f: 'week', n: 1, wd: [6] } }, { id: 't2', text: 'Pay card', due: '2027-01-05' }, { id: 't3', text: 'No day', status: 'inbox' }, { id: 't4', text: 'Done', due: '2027-01-05', done: true }]);
const W = X.writeIcs(st, tk, { from: SAT, to: '', tasks: true, tz: 'America/New_York', ms: at(SAT, '17:00') }), B = X.readIcs(W.text, SAT, {});
T('out: counts, line length, line ends', W.events === 4 && W.tasks === 2 && W.text.split('\r\n').every((l) => Buffer.byteLength(l) <= 75) && !/[^\r]\n/.test(W.text) && !/No day|Gone|SUMMARY:Done/.test(W.text), [W.events, W.tasks]);
const occ = (ev, title) => C.expand(ev, SAT, '2027-05-10').filter((e) => e.title === title).map((e) => `${e.occ} ${e.start} ${e.end}`).join();
for (const e of st.events.filter((x) => x.title !== 'Gone')) T('out and back: ' + e.title.slice(0, 20), occ(B.rows.flatMap((r) => r.all || []), e.title) === occ([e], e.title), [occ(B.rows.flatMap((r) => r.all), e.title).slice(0, 200), occ([e], e.title).slice(0, 200)]);
T('out and back: a repeating task', B.rows.some((r) => r.title === 'Call mom' && r.e.repeat === 'weekly' && r.e.start === '15:00' && r.e.end === '15:20'));
T('out: only the days asked for', (() => { const w = X.writeIcs(st, tk, { from: SAT, to: '2027-01-02', tasks: true, tz: 'Europe/Athens', ms: 0 }); return w.events === 1 && w.tasks === 1 && !/TZID/.test(w.text) && /UNTIL=20270102/.test(w.text); })());

/* ---- 7. what is saved */
{ const t = X.taskOf(P('pack for the trip: passport, charger tomorrow 5pm low energy !2 45 min'), 1), n = C.normTask(t); T('a task is the planner\'s own shape', n.text === 'pack for the trip' && n.checklist.length === 2 && n.energy === 'low' && n.prio === 2 && n.est === 45 && n.due === '2026-12-27', n); }
T('an event on two weekdays is two weekly events', X.eventsOf(P('class every monday and wednesday 10-11am until march'), SAT).map((e) => `${e.day} ${e.start} ${e.end} ${e.repeat} ${e.until}`).join() === '2026-12-28 10:00 11:00 weekly 2027-03-31,2026-12-30 10:00 11:00 weekly 2027-03-31');
T('the first Friday of every month, a year and more ahead', (() => { const e = X.eventsOf(P('project review the first friday of every month 10am'), SAT); return e.length === 24 && e[1].day === '2027-02-05' && e.every((x) => C.dow(x.day) === 5 && Number(x.day.slice(8)) < 8); })());
T('3:15 alone asks morning or afternoon', P('pick up Sam at 3:15').early === true && P('pick up Sam at 3:15am').early === false && P('leave in 9 hours').early === false);
T('an event every 3 days becomes single days', X.eventsOf(P('event: walk every 3 days 4pm'), SAT).length === 24);
T('an evening event ends the same day', X.eventsOf(P('party 10pm-1am saturday'), SAT)[0].end === '23:59');
{ const s = C.normState({ events: [{ id: 'a', title: 'Gym', day: '2026-12-28', start: '07:00', end: '08:00' }], prefs: { wake: '06:30', sleep: '22:30' } }), c = X.clash(P('call Ana monday 7:30am 30 min'), s, [], SAT, 1020); T('a clash names the event and the next free time', c && c.with === 'Gym' && c.free === '08:00', c); T('no clash next to it', X.clash(P('call Ana monday 8am'), s, [], SAT, 1020) === null); }
T('offers are never applied by themselves', P('send the invoice').dept === '' && X.offers(P('send the invoice'), []).dept === 'business' && X.offers(P('gym'), [{ text: 'Gym', est: 60, actual: 50 }, { text: 'gym', est: 60 }]).est === 50);

console.log(`${ok} checks passed, ${bad.length} failed (${SENT.length} sentences, ${OLD.length} older phrases on 4 clocks)`); for (const b of bad) console.log('FAIL ' + b);
fs.rmSync(tmp, { recursive: true, force: true }); process.exit(bad.length ? 1 : 0);
