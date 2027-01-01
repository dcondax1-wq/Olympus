/* "make it noon", "move it to Sunday", "cancel that" = the newest thing he made in this talk, whatever list it stands on. If that thing cannot be moved he says so and changes nothing, never the one before it.
 * 2027-01-01: after a calendar entry, a note, a debt or a website "cancel that" took the older task (the dentist) off his list and "make it 2" moved it.
 *   node tests/test_p0101_newest_thing.cjs [words of one talk]        made-up things only, nothing leaves the page. Every talk starts with the dentist, and the dentist must never move. */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), ROOT = path.join(process.env.JROOT || path.join(__dirname, '..'), 'tools/web_public');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
const day = (n) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return d; }, iso = (n) => { const d = day(n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }, W = (n) => day(n).toLocaleDateString('en-US', { weekday: 'long' });
process.env.TZ = 'America/New_York';
const ev = (k, x) => k.events.filter((e) => x.test(e.title)), at = (x, d, h) => (k) => { const L = ev(k, x); return L.length === 1 && L[0].day === iso(d) && L[0].start === h; }, gone = (x) => (k) => !ev(k, x).length && !k.tasks.some((t) => x.test(t.text)), task = (x, h) => (k) => k.tasks.some((t) => x.test(t.text) && t.time === h);
const LUNCH = 'add event lunch with Dana tomorrow at 1', HAIR = `I have a haircut on ${W(2)} at 3`, SAYS = /nothing (?:was |is |has )?(?:been )?(?:changed|moved)|changed nothing/i;
// [what he says after the dentist ..., what must stand then, what the last answer must say, what no answer may say]
const TALKS = [
  /* found on 2027-01-01 */
  [[LUNCH, 'make it 2'], at(/^Lunch with Dana$/, 1, '14:00'), /Lunch with Dana/],
  [[LUNCH, `move it to ${W(3)}`], at(/^Lunch with Dana$/, 3, '13:00'), /Lunch with Dana/],
  [[LUNCH, 'cancel that'], gone(/Lunch/), /Lunch with Dana/],
  [[HAIR, 'make it 4'], at(/^Haircut$/, 2, '16:00'), /Haircut/],
  [[HAIR, 'push it back an hour'], at(/^Haircut$/, 2, '16:00'), /Haircut/],
  [[`put lunch with Sam in for ${W(2)} at noon`, 'move it to 1'], at(/^Lunch with Sam$/, 2, '13:00'), /Lunch with Sam/],
  [['put the gym in there tomorrow at 11', 'nah make it noon'], at(/^Gym$/, 1, '12:00'), /Gym/],
  [['put the gym in tomorrow at 11'], at(/^Gym$/, 1, '11:00'), /Gym/, /how much/i],
  [['put the gym in tomorrow at 11', 'make it noon'], at(/^Gym$/, 1, '12:00'), /Gym/, /how much/i],
  [['put the gym in tomorrow at 11', 'cancel that'], gone(/Gym/i), /Gym/, /how much/i],
  [[HAIR, 'undo', 'make it 4'], gone(/Haircut/), SAYS],
  [['I owe Mike 30', 'make it noon'], null, SAYS],
  [['take a note: the gate code is on the fridge', 'make it noon'], null, SAYS],
  [['add milk to my shopping list', 'make it noon'], null, SAYS],
  [['I spent 12 on lunch', 'make it noon'], null, SAYS],
  [['build a website for a bakery called Sunrise', 'cancel that'], null, null],
  [['my goal is 3 clients by march', 'cancel that'], null, /3 clients/],
  [['my goal is 3 clients by march', `move it to ${W(3)}`], null, SAYS],
  [['remind me every day at 8 to stretch', 'make it 9'], null, null],
  [['remind me every day at 8 to stretch', 'cancel that'], null, null],
  [[LUNCH, 'mark it done'], at(/^Lunch with Dana$/, 1, '13:00'), SAYS],
  /* ten more of the same kind */
  [[`I have a meeting with Leo on ${W(3)} at 10`, 'actually make that 10:30'], (k) => at(/Leo/i, 3, '10:30')(k) || task(/Leo/i, '10:30')(k), /Leo/i],
  [[`schedule a call with Nina on ${W(2)} at 2 pm`, 'can you move that to 3 pm'], at(/Nina/, 2, '15:00'), /Nina/],
  [[`add event movie night on ${W(4)} at 8 pm`, 'never mind, cancel it'], gone(/Movie/i), /Movie night/i],
  [[`add event team call on ${W(3)} at 10`, 'move it up an hour'], at(/Team call/i, 3, '09:00'), /Team call/i],
  [[`I have a checkup on ${W(3)} at 2`, 'what is 15% of 80', `push it to ${W(4)}`], at(/Checkup/i, 4, '14:00'), /Checkup/i],
  [[LUNCH, 'make it 2', 'no make it 3'], at(/^Lunch with Dana$/, 1, '15:00'), /Lunch with Dana/],
  [[HAIR, 'remind me to call Priya tomorrow at 4 pm', 'make it 5'], (k) => at(/^Haircut$/, 2, '15:00')(k) && task(/Priya/, '17:00')(k), /Priya/],
  [[LUNCH, HAIR, 'make it 4'], (k) => at(/^Lunch with Dana$/, 1, '13:00')(k) && at(/^Haircut$/, 2, '16:00')(k), /Haircut/],
  [[`add a task: buy paint on ${W(3)} at 10`, LUNCH, 'delete it'], (k) => gone(/Lunch/)(k) && task(/buy paint/, '10:00')(k), /Lunch with Dana/],
  [['take a note: the gate code is on the fridge', 'delete that'], null, /gate code/],
  /* traps met while fixing it */
  [['put the gym in tomorrow at 11', `what is on ${W(1)}`, 'move it to 2'], at(/^Gym$/, 1, '14:00'), /Gym/],
  [[HAIR, 'delete the haircut', 'yes', 'make it 4'], gone(/Haircut/), SAYS],
  [[HAIR, 'delete the haircut', 'yes', 'undo', 'make it 4'], at(/^Haircut$/, 2, '16:00'), /Haircut/],
  [['remind me to call Priya tomorrow at 4 pm', 'cancel that', 'make it 5'], (k) => !task(/Priya/, '17:00')(k), SAYS],
  [['remind me to call Priya tomorrow at 4 pm', 'undo', 'make it 5'], (k) => !task(/Priya/, '17:00')(k), SAYS],
  [['Leo owes me 50', 'cancel that'], null, /Leo owes you/],
  [['remember that my locker is 14', 'NEW', 'Add a task: call the dentist tomorrow at 9', 'remember that my locker is 14', 'make it noon'], null, SAYS],
  [['put a tile on my home page that counts my clients', 'cancel that'], null, SAYS],
  [['my idea is a car wash app', 'make it 4'], null, SAYS],
  [['draft a text to Sam that I am late', 'make it noon'], null, null],
  [['my phone bill is 60 due the 12th', 'cancel that'], null, /phone/],
  [['i got paid 200 from Sam', 'mark it done'], null, SAYS],
  [['track reading as a habit', 'make it noon'], null, SAYS],
  [['my goal is 3 clients by march', 'make it 5'], null, /5 clients/],
  [['add event lunch with Dana at 1', 'make it 3', 'yes'], (k) => ev(k, /^Lunch with Dana$/).length === 1 && ev(k, /^Lunch with Dana$/)[0].start === '15:00', /./],
  [[LUNCH, 'yes'], at(/^Lunch with Dana$/, 1, '13:00'), /^(?!.*(?:taken back|undone))/i],          // "yes" after 'Say "undo" to take it back' is no undo
  /* the dentist himself is still his to move, also after a new talk */
  [['make it noon'], task(/dentist/, '12:00'), /dentist/, null, '12:00'],
  [[LUNCH, 'NEW', 'move the dentist to 10'], (k) => task(/dentist/, '10:00')(k) && at(/^Lunch with Dana$/, 1, '13:00')(k), /dentist/, null, '10:00'],
];
let n = 0, bad = 0; const ok = (name, x, d) => { n++; if (!x) { bad++; console.log('FAIL', name, '->', JSON.stringify(d).slice(0, 900)); } };
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); });
  await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const b = await chromium.launch({ args: ['--disable-gpu', '--disable-3d-apis'] });
  const talk = async ([L, stands, says, never, his]) => {          // his: the hour he gave the dentist himself
    const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(); await c.route(/^https?:\/\/(?!127)/, (q) => q.abort());
    await p.goto(`http://127.0.0.1:${srv.address().port}/renaissance/more.html?nointro=1`); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 200 });
    const out = []; for (const s of ['Add a task: call the dentist tomorrow at 9', ...L]) out.push([s, await p.evaluate(async (x) => (x === 'NEW' ? (window.JARVIS_SMART.newTalk(), 'a new talk') : String(((await window.JARVIS_SMART.ask(x)) || {}).text || '')), s)]); await p.waitForFunction(() => /dentist/.test(localStorage.getItem('ren.planner.tasks') || ''), null, { timeout: 9000, polling: 200 }).catch(() => null); await p.waitForTimeout(1500);          // the two lists meet a moment after an answer
    const kept = await p.evaluate(() => { const g = (k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }; return { tasks: (g('ren.planner.tasks') || []).map((t) => ({ text: t.text, due: t.due, time: t.time, done: !!t.done })), events: ((g('ren.planner.v2') || {}).events || []).map((e) => ({ title: e.title, day: e.day, start: e.start })) }; }), name = L.join(' | '), d = { out: out.slice(1), kept }, last = out[out.length - 1][1];
    const den = kept.tasks.filter((t) => /dentist/.test(t.text)); ok(`${name}: the dentist stays as it was`, den.length === 1 && den[0].due === iso(1) && den[0].time === (his || '09:00') && !den[0].done, d); ok(`${name}: the answer is not about the dentist`, last && (his || !/dentist/i.test(last)), d);
    if (stands) ok(`${name}: kept as he said`, stands(kept), d); if (says) ok(`${name}: said so`, says.test(last), d); if (never) ok(`${name}: no wrong question`, !out.some((x) => never.test(x[1])), d); await c.close(); };
  const only = process.argv.slice(2).join(' '), Q = TALKS.filter((t) => !only || t[0].join(' | ').includes(only)); await Promise.all([0, 1].map(async () => { while (Q.length) { const t = Q.shift(); await talk(t).catch((e) => ok(t[0].join(' | '), false, String(e).slice(0, 300))); } })); await b.close(); srv.close(); console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e.stack || e).slice(0, 700)); process.exit(1); });
