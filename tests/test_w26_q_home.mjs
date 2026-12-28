// Quality wave 12-26, q-home: Home, the old Home, Settings, the widgets, Personal's quick add. No browser, no network, about a second.
//   node tests/test_w26_q_home.mjs
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools', 'web_public');
const require = createRequire(import.meta.url), read = (p) => fs.readFileSync(path.join(WEB, p), 'utf8'), mod = (p) => import(pathToFileURL(path.join(WEB, p)).href);
let bad = 0; const ok = (name, c, info) => { if (!c) bad += 1; console.log((c ? '[PASS] ' : '[FAIL] ') + name + (c ? '' : '  -> ' + JSON.stringify(info))); };

// Personal: the words he would really type
const { parseQuick } = await mod('renaissance/personal_quick.js'), q = (s) => parseQuick(s, '2026-12-26', '', '17:30');
let r = q('Shift Friday noon to 8'); ok('noon to 8 is a shift, not an $8 bill', r.kind === 'shift' && r.rec.start === '12:00' && r.rec.end === '20:00', r);
r = q('Work Mon-Fri 4pm-midnight'); ok('midnight ends a shift', r.kind === 'shift' && r.rec.end === '00:00' && r.rec.days.length === 5, r);
r = q('Spotify 11.99 first of the month'); ok('first of the month = the 1st, monthly', r.rec && r.rec.due === '2027-01-01' && r.rec.every === 'month' && r.rec.amount === 11.99, r);
r = q('WiFi 60 end of month'); ok('end of month = the last day', r.rec && r.rec.due === '2026-12-31' && r.rec.amount === 60, r);
r = q('Car insurance 600 every 6 months due jan 5'); ok('every 6 months: $600 once, never $6 a month', r.kind === 'bill' && r.rec.amount === 600 && r.rec.every === 'once' && /every 6 months/.test(r.rec.name), r);
r = q('Work new years eve 9-2'); ok("a shift on New Year's Eve lands on Dec 31, not tomorrow", r.kind === 'shift' && r.rec.date === '2026-12-31' && r.rec.start === '09:00', r);
r = q('Work thanksgiving 7-3'); ok('Thanksgiving is the fourth Thursday', r.rec && r.rec.date === '2027-11-25', r);
r = q('Work tonight 10 to 6'); ok('tonight 10 to 6 is a night shift', r.rec && r.rec.start === '22:00' && r.rec.end === '06:00', r);
r = q('Dentist next saturday'); ok('next Saturday, said on a Saturday, is a week away', r.rec && r.rec.date === '2027-01-02', r);
r = q('Paycheck 500 friday'); ok('a paycheck is a date, not a bill to pay', r.kind === 'date' && r.rec.date === '2027-01-01', r);
r = q('Work christmas market sat 9-5'); ok('a named weekday beats the holiday word', r.rec && r.rec.date === '2026-12-26' || r.rec && r.rec.date === '2027-01-02', r);
r = q('Rent 1450 the 1st'); ok('the plain way still works', r.rec && r.rec.due === '2027-01-01' && r.rec.name === 'Rent', r);

// widgets: a quiet PC still shows the accounts, and his own PC-off day is not an alarm
const W = require(path.join(WEB, 'widget', 'olympus-widget.js')), NQ = require(path.join(WEB, 'widget', 'nq-now.js'));
const now = 1798323600, board = { accounts: [{ name: 'Zlarior', plan: 'MFFU Builder 50K', status: 'live', stage: 'eval', balance: 51000, room: 500, to_pass: 2000, target_balance: 53000, src_t: now - 7200 },
  { name: 'ATLAS', plan: 'MFFU Builder 25K (funded)', status: 'live', stage: 'funded', balance: 25400, room: 500, to_pass: null, src_t: now - 7200 }, { name: 'Old', plan: '25K', status: 'closed', stage: 'eval', balance: 1 }] };
let m = W.fromBoard(board, now, true);
ok('widget: the last report fills it when the PC is quiet; a closed account is left out', m.src === 'REPORT' && m.accounts.length === 2 && m.accounts[0].name === 'Zlarior 50K' && m.accounts[0].room_frac === 0.25, m);
ok('widget: a funded account counts from $0', m.accounts[1].balance === 400 && m.accounts[1].to_label === 'to payout', m.accounts[1]);
ok('widget: PC off by choice is calm, a silent PC is not', m.pc.level === 'rest' && W.fromBoard(board, now, false).pc.level === 'bad' && W.fromBoard({}, now) === null, m.pc);
ok('widget: pc_off.json read by the New York day', W.offDay({ days: ['2026-12-26'] }, now) && !W.offDay({ days: ['2026-12-25'] }, now) && !W.offDay(null, now));
ok('widget: a paper result older than a week is not shown', W.kalshiPaper({ paper: { net: 5, updated: '2026-11-17T00:00:00Z' } }, now) === null);
const lite = { t: now - 7200, kind: 'le-live', board: { lit: {}, atlas: {} } }, a = NQ.model(lite, null, null, now, true), b = NQ.model(lite, null, null, now, false);
ok('NQ NOW: PC off is grey and says so; without the plan it stays PC silent', a.chips.length === 2 && a.chips.every((c) => c.text === 'PC off') && /^PC off/.test(NQ.statusLine(a)) && b.chips.every((c) => c.text === 'PC silent') && /^PC silent/.test(NQ.statusLine(b)), [a.chips, b.chips]);

// the old Home
const h8 = await mod('renaissance/home8.js'), ac = await mod('renaissance/actcore.js');
ok("old Home: a planned PC-off day never says 'No report yet'", /^PC off/.test(h8.pill({ has: false, pc: { planned: true }, ops: null }).text) && h8.pill(null).text === 'No report yet');
const long = 'word '.repeat(60), it = ac.build({}, { src: { dec: { items: [{ question: long, status: 'yes', answered: '2026-12-20' }] } } }, now)[0];
ok('activity: a long question ends at a word, with the dots', it && /word…$/.test(it.title), it);
const h2 = read('renaissance/home2.js');
ok('old Home: the agency lines come from the agency file; no typed-in sample list', /agency_bot\.json/.test(h2) && !/20-business/.test(h2));
ok('old Home: a $0 trade is not a win', /x\.usd >= 1/.test(h2));

// Home: search and the old map links
const ha = read('renaissance/home-a.js'), src = ha.slice(ha.indexOf('const ALSO'), ha.indexOf('function search()')), hit = new Function(src + '; return hit;')();
const rooms = JSON.parse(read('renaissance/rooms.js').split('/*ROOMS*/')[1].split('/*END ROOMS*/')[0].replace(/^\s*/, '')), items = rooms.flatMap((x) => x.items.map((y) => (y.t + ' ' + y.d + ' ' + x.name).toLowerCase()));
const none = ['news', 'calendar', 'backtest', 'password', 'losses', 'charts', 'evals', 'client', 'reminder', 'todo', 'drawdown', 'payouts', 'shift', 'theme'].filter((w) => !items.some((t) => hit(t, w)));
ok('Home search: everyday words find a page', !none.length, none);
ok('Home: home.html#map (three old pages send him there) opens Every page', /h === 'map'/.test(ha) && /id === 'map'/.test(ha));
ok('Settings: no frozen status card, no 57-day-old numbers', !/data-dash3d/.test(read('settings/index.html')));
const SC = await mod('settings/settingscore.js');
ok('Settings: the planner, personal and money records are named, and clearing them is not called a mere choice', ['ren.planner.v2', 'ren.planner.tasks', 'ren.personal.v1', 'ren.money.v1'].every((k) => SC.KNOWN_KEYS.some((x) => x[0] === k) && SC.CURRENT_KEYS.includes(k)) && /export before you clear/.test(SC.aboutOf('ren')) && SC.groupOf('ren.planner.v2').name !== 'Ren');
ok('Settings: nothing tells him to go live', !/go live yourself/.test(read('settings/index.html')));
// Home on a deadline day and on a Sunday
const { marketOf } = await mod('renaissance/nqline.js'), at = (t) => Date.parse(t) / 1000;
ok('Sunday afternoon is still the weekend; Monday 5:30 PM is the daily break', /for the weekend/.test(marketOf(at('2026-12-27T21:00:00Z')).words) && /daily break/.test(marketOf(at('2026-12-28T22:30:00Z')).words), marketOf(at('2026-12-27T21:00:00Z')));
const pureNow = ha.slice(ha.indexOf('const $0 ='), ha.indexOf('/*END NOW*/'));
const nowLine = new Function('const num = (v) => (typeof v === "number" && isFinite(v) ? v : null);' + pureNow + '; return nowLine;')();
const day = (t, st) => ({ now: at(t), pc: { state: st, planned: false, label: 'PC silent' }, k7: { hard: '2026-12-28', due: 2, n: 5, on: true } });
let nl = nowLine(day('2026-12-28T14:40:00Z', 'down'), [], 'LIT', '3:15 PM ET', false);
ok('a silent PC on the deadline day: the deadline leads, the silence is the reason', nl.t === '2 accounts need a trade today' && /PC is silent/.test(nl.s), nl);
nl = nowLine(day('2026-12-28T20:30:00Z', 'down'), [], 'LIT', '3:15 PM ET', true);
ok('after the last time to start the bot it stops asking for it', /needed a trade today/.test(nl.t) && /last time/.test(nl.s), nl);
nl = nowLine(day('2026-12-28T01:00:00Z', 'down'), [], 'LIT', '3:15 PM ET', false);
ok('Sunday 8 PM in New York is still the day before', nl.t === '2 accounts need a trade tomorrow', nl);
const HD = { day: '2026-12-28', n: 5, next: '2027-01-04' };
nl = nowLine(day('2026-12-28T20:30:00Z', 'down'), [], 'LIT', '3:15 PM ET', true, HD);
ok('he traded every account by hand: no more asking, and it says the PC has not confirmed it', nl.t === 'You traded all 5 accounts today' && /not confirmed/.test(nl.s) && /Jan.4/.test(nl.s) && nl.tone !== 'bad', nl);
nl = nowLine(day('2026-12-28T14:40:00Z', 'down'), [], 'LIT', '3:15 PM ET', false, { ...HD, n: 3 });
ok('three of five by hand is not enough: it still asks', /need a trade today/.test(nl.t), nl);
nl = nowLine(day('2026-12-28T14:40:00Z', 'down'), [], 'LIT', '3:15 PM ET', false, { ...HD, day: '2026-12-21' });
ok('an older hand day never hides a new deadline', /need a trade today/.test(nl.t), nl);
nl = nowLine({ ...day('2026-12-28T21:30:00Z', 'down'), k7: { hard: '2027-01-04', due: 5, n: 5, on: true } }, [], 'LIT', '', false, HD);
ok('the PC post expired and the clocks already moved: it still says he traded today', nl.t === 'You traded all 5 accounts today', nl);
nl = nowLine({ ...day('2026-12-29T14:40:00Z', 'down'), k7: { hard: '2027-01-04', due: 5, n: 5, on: true } }, [], 'LIT', '', false, HD);
ok('the day after: the silence is the news, no deadline is made up', nl.t === 'PC silent', nl);
const hoursOf = new Function(/const hoursOf = [^\n]+/.exec(read('renaissance/personal.js'))[0] + '; return hoursOf;')(), H = (s, e) => ({ s: s * 36e5, e: e * 36e5 });
ok('Personal: overlapping shifts count the shared hours once (9-5 with 9-2 = 8 h; 9-12 with 13-17 = 7 h)', hoursOf([H(9, 17), H(9, 14)]) === 8 && hoursOf([H(13, 17), H(9, 12)]) === 7 && hoursOf([]) === 0, hoursOf([H(9, 17), H(9, 14)]));
console.log(bad ? `${bad} FAILED` : 'q-home: all passed'); process.exit(bad ? 1 : 0);
