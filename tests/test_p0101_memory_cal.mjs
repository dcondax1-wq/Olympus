/* "what is on my calendar today": his Planner, his Google events and a calendar on his Mac, and the plain word when none is connected.      node tests/test_p0101_memory_cal.mjs */
import { createCal, ofCal, span } from '../tools/web_public/jarvis/mem/cal.js';
let n = 0, bad = 0; const ok = (name, c, x) => { n++; if (!c) { bad++; console.log(`[FAIL] ${name}  -> ${JSON.stringify(x)}`); } };
const NOW = new Date(2027, 0, 1, 10, 0).getTime(), ev = (id, title, day, start, end) => ({ id, title, day, start, end: end || '', cal: 'personal' });
const box = (o) => { const m = { ...o }; return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = v; } }; };
const make = (ev0, x = {}) => createCal({ now: () => NOW, wait: 60, run: x.run || (async () => ({ say: 'Today: nothing is written down. No calendar is read here, so appointments that are only there are not in this.', items: [] })), storage: box({ 'ren.planner.v2': JSON.stringify({ v: 2, events: ev0 }), 'ren.planner.tasks': JSON.stringify(x.tasks || []), ...(x.google ? { 'ren.personal.google.events': JSON.stringify(x.google) } : {}) }) });
/* which sentences are his calendar */
for (const q of ['what is on my calendar today', 'whats on my calendar', "what's on the calendar tomorrow?", 'check my calendar', 'do i have any appointments tomorrow', 'any meetings today', 'do i have anything on my calendar', 'what does my calendar look like this week', 'when is my next appointment', 'my calendar', 'can you check my calendar for friday', 'is my calendar connected', 'can you see my google calendar']) ok(`his calendar: ${q}`, ofCal(q), q);
for (const q of ['add dinner with sam to my calendar friday at 7', 'what is on the economic calendar today', 'any news on the calendar', 'put the dentist on my calendar', 'move my meeting to 3', 'what is a meeting point', 'how long are meetings on average', 'open my calendar', 'what should i do today', 'show me my calendar', 'what is a lunar calendar', 'cancel my appointment', 'my sister has an appointment tomorrow', 'i have a meeting at 3', 'which page has the calendar button', 'how do i prepare for meetings', 'who invented the calendar', 'what is on my list']) ok(`not his calendar: ${q}`, !ofCal(q), [q, ofCal(q)]);
/* the days */
const S = (q) => { const s = span(q, '2027-01-01'); return s && `${s.from}..${s.to}`; };
for (const [q, w] of [['my calendar', '2027-01-01..2027-01-01'], ['tomorrow', '2027-01-02..2027-01-02'], ['day after tomorrow', '2027-01-03..2027-01-03'], ['on friday', '2027-01-08..2027-01-08'], ['on monday', '2027-01-04..2027-01-04'], ['this weekend', '2027-01-02..2027-01-03'], ['next week', '2027-01-04..2027-01-10'], ['this week', '2027-01-01..2027-01-07'], ['on jan 15', '2027-01-15..2027-01-15'], ['on the 20th', '2027-01-20..2027-01-20'], ['on 2/3', '2027-02-03..2027-02-03']]) ok(`days: ${q}`, S(q) === w, S(q));
ok('yesterday is for somebody else', span('yesterday', '2027-01-01') === null);
/* the answers */
let C = make([]), a = (await C.hear('what is on my calendar today')).text; ok('empty and not connected: both are said', /^Nothing on your calendar today\./.test(a) && /No Google or Apple calendar is connected/.test(a), a);
C = make([ev('e1', 'Dinner with Sam', '2027-01-08', '19:00', '20:00'), ev('e2', 'Dentist', '2027-01-01', '14:00', '15:00')], { tasks: [{ id: 't1', text: 'Send the quote', due: '2027-01-01', done: false }] });
a = (await C.hear('whats on my calendar today')).text; ok('what is on it, with the time, and the task due', /^Today: Dentist at 2:00 PM\./.test(a) && /due today: Send the quote/.test(a) && /No Google or Apple calendar is connected/.test(a), a);
a = (await C.hear('whats on my calendar friday')).text; ok('a dinner he added is there on its day, and the limit is not said twice', /Dinner with Sam at 7:00 PM/.test(a) && !/connected/.test(a), a);
a = (await C.hear('when is my next appointment')).text; ok('the next one', /^Next: Dentist at 2:00 PM, today\./.test(a), a);
a = (await C.hear('what does my calendar look like next week')).text; ok('a week, day by day', /Friday|Jan 8/.test(a) && /Dinner with Sam/.test(a) && !/Dentist/.test(a), a);
a = (await C.hear('is my calendar connected')).text; ok('connected: no, and how', /^No\./.test(a) && /Personal/.test(a), a);
C = make([], { google: { at: NOW - 6e4, events: [{ t: 'Team call', s: new Date(2027, 0, 1, 16, 30).toISOString(), e: new Date(2027, 0, 1, 17, 0).toISOString() }] } });
a = (await C.hear('any meetings today')).text; ok('his Google events count, nothing about "not connected"', /Team call at 4:30 PM/.test(a) && !/No Google/.test(a), a);
C = make([], { google: { at: NOW - 3 * 36e5, events: [] } }); a = (await C.hear('whats on my calendar today')).text; ok('an old reading says how old it is', /last read today at 7:00 AM/.test(a), a);
C = make([], { run: async (tool, { day }) => ({ say: 'Today: 1 appointment.', day, items: day === '2027-01-01' ? [{ at: new Date(2027, 0, 1, 11, 0).getTime() / 1000, title: 'Haircut' }, { title: 'a task', due: day }] : [] }) });
a = (await C.hear('whats on my calendar today')).text; ok('a calendar on his Mac counts', /Haircut at 11:00 AM/.test(a) && !/connected/.test(a), a);
C = make([], { run: () => new Promise(() => {}) }); a = (await C.hear('whats on my calendar today')).text; ok('the engine does not answer: he says what he did not check', /could not check/.test(a), a);
C = make([ev('e1', 'Dinner with Sam', '2027-01-08', '19:00', '20:00'), ev('e2', 'Family christmas lunch', '2027-01-09', '12:00', '13:00')]);
for (const q of ['when is dinner with sam', "what time is dinner with sam?", "when's the dinner"]) { a = ((await C.hear(q)) || {}).text; ok(`by its name: ${q}`, a === 'Dinner with Sam: Fri Jan 8 at 7:00 PM.' && C.has(q), a); }
for (const q of ['when is christmas', 'when is the fed meeting', "when is sam's birthday", 'what time is it', 'what time is it in paris', 'when is the eclipse']) ok(`not by its name: ${q}`, (await C.hear(q)) === null && !C.has(q), q);
C = make([]); ok('not a question about it: null', (await C.hear('add lunch to my calendar')) === null);
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
