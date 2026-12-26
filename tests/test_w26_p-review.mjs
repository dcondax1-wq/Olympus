/* The planner's Review part (renaissance/plx/review*.js, wave 12-26): the counting on a made-up week, then the real planner.html with it.
 *   node tests/test_w26_p-review.mjs        about 15 s, no network (every request off the local port is refused) */
process.env.TZ = 'America/New_York';
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const { chromium } = createRequire('/opt/')('playwright'); const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../tools/web_public');
const C = await import(path.join(WEB, 'renaissance/plancore.js')), K = await import(path.join(WEB, 'renaissance/plx/reviewcore.js'));
let bad = 0, n = 0; const T = (name, ok, x) => { n++; if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : '  ' + JSON.stringify(x)}`); };
const at = (d, hm) => { const [y, m, q] = d.split('-').map(Number), [h, i] = hm.split(':').map(Number); return new Date(y, m - 1, q, h, i).getTime(); };
const WS = '2026-12-07', D = (i) => C.addDays(WS, i), TODAY = D(3);

/* ------------------------------------------------------------------ the counting */
{
  const tasks = C.normTasks([
    { id: 'a', text: 'Kept', due: D(0), done: true, doneAt: at(D(0), '10:00'), prio: 1, est: 30, dept: 'business' }, { id: 'b', text: 'Late', due: D(0), done: true, doneAt: at(D(2), '10:30'), est: 60, dept: 'business' },
    { id: 'c', text: 'Moved on', due: D(9), history: [{ t: 1, a: 'moved', d: `${D(1)} -> ${D(2)}` }, { t: 2, a: 'moved', d: `${D(2)} -> ${D(4)}` }, { t: 3, a: 'moved', d: `${D(4)} -> ${D(9)}` }] }, { id: 'd', text: 'Open', due: D(1) }, { id: 'e', text: 'Ahead', due: D(5) },
    { id: 'f', text: 'Extra', status: 'today', done: true, doneAt: at(D(3), '11:00') }, { id: 'g', text: 'Other week', due: D(-3), done: true, doneAt: at(D(-3), '09:00') }, { id: 'h', text: 'Today still', due: TODAY },
  ]);
  const st = C.normState({ prefs: { wake: '07:00', sleep: '23:00', fixed: [{ label: 'Shift', days: [1], start: '09:00', end: '12:00', kind: 'work' }] }, events: [{ id: 'e1', title: 'Gym', cal: 'fitness', day: D(1), start: '18:00', end: '19:00' }, { id: 'e2', title: 'Later today', cal: 'personal', day: TODAY, start: '20:00', end: '22:00' }],
    focus: [{ id: 's', task: 'b', start: at(D(0), '11:30'), mins: 60, full: true }], days: { [D(2)]: { top3: [{ text: 'A line of its own', done: true }] } }, waiting: [{ id: 'w', text: 'Files', who: 'the printer' }] });
  const W = K.week(C, tasks, st, WS, TODAY);
  T('a week: done on the day, later, moved on, open, still to come and not planned each count once', JSON.stringify(W.n) === JSON.stringify({ kept: 2, late: 1, moved: 1, open: 1, ahead: 2, extra: 1 }) && W.due === 5 && W.done === 3 && W.pct === 60, W.n);
  T('a moved task stays on the day it was first planned for', W.days[1].items.map((x) => x.text + x.s).join() === 'Moved onmoved,Openopen', W.days[1]);
  T('nothing planned: no percent, not 0', K.week(C, [], C.blank(), WS, TODAY).pct === null);
  const A = K.byArea(C, tasks, st, WS, D(6), TODAY, 1000), row = (id) => A.rows.find((x) => x.id === id) || {};
  T('time: a focus hour inside a shift counts once, events that are not over do not count, a timed task does not count its length too', A.focus === 60 && row('work').cal === 150 && row('fitness').cal === 60 && !row('personal').sum && row('business').set === 30 && A.sum === 300, A);
  const few = K.hours(C, tasks, st, K.BLANK, TODAY); T('best hours: a short history says so', few.enough === false && few.need === 20 && few.best === null, few);
  const mk = (f, k) => C.normTasks(Array.from({ length: k }, (_, i) => ({ id: 'z' + i, text: 'x', done: true, doneAt: at(C.addDays(TODAY, -(i % 20)), f(i)) })));
  const clear = K.hours(C, mk((i) => (i % 3 ? '09:' : '10:') + String(10 + (i * 7) % 50), 40), st, K.BLANK, TODAY), flat = K.hours(C, mk((i) => String(7 + (i * 5) % 16).padStart(2, '0') + ':' + String(10 + (i % 5) * 9), 48), st, K.BLANK, TODAY);
  T('best hours: a real pattern is named with its base rate, an even spread is called luck', clear.clear && clear.best.from === 9 && clear.best.even === 13 && flat.enough && !flat.clear, { clear: clear.best, flat: flat.best, l: flat.luck });
  const heap = C.normTasks(Array.from({ length: 30 }, (_, i) => ({ id: 'q' + i, text: 'x', done: true, doneAt: at(C.addDays(TODAY, -(i % 10)), '21:0' + Math.floor(i / 10)) }))); T('best hours: a heap ticked in one go is not work done at 9 PM', K.hours(C, heap, C.blank(), K.BLANK, TODAY).batch === 30 && K.hours(C, heap, C.blank(), K.BLANK, TODAY).n === 0);
  const TR = K.trend(C, tasks, st, WS, TODAY), R = K.draft(C, tasks, st, K.BLANK, W, TR, { tasks, goals: [] }, TODAY, 1000);
  T('the review writes itself from the entries and nothing else', /Finished 3 tasks, and 3 of the 5 I had planned \(60%\)\. What counted: Kept\./.test(R.done) && /Still open: Open\./.test(R.loops) && /Moved on \(3 times\)/.test(R.loops) && /Files \(the printer\)/.test(R.loops) && R.goals === '', R);
  const E = K.draft(C, [], C.blank(), K.BLANK, K.week(C, [], C.blank(), WS, TODAY), K.trend(C, [], C.blank(), WS, TODAY), {}, TODAY, 1000); T('an empty phone gives no words at all', Object.values(E).every((v) => v === ''), E);
  T('wins: the highest priority that got done is offered, one he kept is not offered twice', K.wins(C, tasks, st, W, TR, TODAY).ideas.map((x) => x.text).join() === 'Kept' && K.wins(C, tasks, { ...st, wins: [C.normWin({ day: D(0), text: 'Kept' })] }, W, TR, TODAY).ideas.length === 0);
  const days8 = (f) => C.normTasks(Array.from({ length: 8 }, (_, w) => [0, 4].flatMap((k) => [0, 1].map((j) => { const d = C.addDays(WS, -7 * (w + 1) + k); return { id: `y${w}${k}${j}`, text: 'x', due: d, done: f(k, w, j), doneAt: f(k, w, j) ? at(d, '10:00') : 0 }; }))).flat()), wd = K.weekdays(C, days8((k) => k === 0), C.blank(), WS, TODAY);
  T('weekdays: a day the plan always holds is named against one it never does; a small gap is not', wd && wd.best.d === 1 && wd.worst.d === 5 && wd.best.pct === 100 && K.weekdays(C, days8((k, w, j) => (w + j + (k ? 0 : 1)) % 2 === 0), C.blank(), WS, TODAY) === null, wd);
  T('a normal day: 7 days with a tick are needed before it says a number', K.pace(C, days8((k, w) => w < 3), TODAY).enough === false && K.pace(C, days8(() => true), TODAY).mid === 2);
  const now = { day: D(4), min: 70, ms: at(D(4), '01:10') }, cd = K.closingDay(C, now), t2 = C.normTasks(JSON.parse(JSON.stringify(tasks))), s2 = C.normState(JSON.parse(JSON.stringify(st)));
  const r = K.close(C, t2, s2, { day: cd.day, picks: { h: 'done', d: 'next' }, first: 'd', good: 'It worked', why: K.REASONS[0] }, now), g = (id) => t2.find((x) => x.id === id);
  T('1:10 AM still closes the day before, and its ticks belong to that day', cd.day === TODAY && cd.next === D(4) && C.dayOf(new Date(g('h').doneAt)) === TODAY && g('d').due === D(4) && g('d').top === D(4) && r.moved === 1, { cd, r });
  T('the evening is saved in the shape the Reviews page reads', s2.reviews.length === 1 && s2.reviews[0].kind === 'evening' && s2.reviews[0].day === TODAY && s2.reviews[0].a.first === 'Open' && /Ran out of time/.test(s2.reviews[0].a.miss) && C.normState(JSON.parse(JSON.stringify(s2))).reviews[0].a.wins === 'It worked', s2.reviews);
  const Y = K.year(C, tasks, st, { days: { [D(0)]: { mark: 5 } } }, '2026', 'done', TODAY); T('the year: a square for each day with something in it, none for the others', Y.n === 4 && Y.sum === 4 && Y.level(D(1)) === 0 && Y.level(D(0)) === 1 && K.year(C, tasks, st, { days: { [D(0)]: { mark: 5 } } }, '2026', 'mark', TODAY).level(D(0)) === 4, Y.V);
}

/* ------------------------------------------------------------------ the page */
const part = (await import(path.join(WEB, 'renaissance/plx/review.js'))).default, MAN = { v: 1, modules: [{ id: part.id, title: part.title, line: part.line, src: './review.js?v=1', slots: part.slots, order: part.order, page: true, hours: part.hours }] };
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = path.normalize(path.join(WEB, u)); if (u.endsWith('/plx/manifest.json')) { r.writeHead(200, { 'content-type': TYPE['.json'] }); return r.end(JSON.stringify(MAN)); } if (!f.startsWith(WEB) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f); if (u.endsWith('/renaissance/planner.html')) b = b.toString().replace(/<script src="intro\.js[^>]*><\/script>/, ''); r.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); r.end(b); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`, br = await chromium.launch(), errs = [];
const tasks = [{ id: 't1', text: 'Send the proposal', due: TODAY, prio: 1, est: 45, created: 1 }, { id: 't2', text: 'Call the bank', due: TODAY, est: 20, created: 2 }, { id: 't3', text: 'Old invoice', due: D(1), created: 3 }, { id: 't4', text: 'Walk', due: TODAY, done: true, doneAt: at(TODAY, '08:00'), prio: 1, created: 4 }];
async function phone(time, hash) {
  const c = await br.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, timezoneId: 'America/New_York', reducedMotion: 'reduce' }); await c.route('**/*', (r) => (r.request().url().startsWith(base) ? r.continue() : r.abort())); const p = await c.newPage(); p.on('pageerror', (e) => errs.push(e.message));
  await p.clock.install({ time: new Date(at(TODAY, time)) }); await p.addInitScript((s) => { if (!localStorage.getItem('ren.planner.tasks')) localStorage.setItem('ren.planner.tasks', s); }, JSON.stringify(tasks));
  await p.goto(base + '/renaissance/planner.html' + hash); await p.waitForFunction(() => window.OlyPlx && window.OlyPlx.parts().length, null, { timeout: 15000 }); await p.waitForTimeout(500); return { c, p };
}
const plan = (p) => p.evaluate(() => ({ t: JSON.parse(localStorage.getItem('ren.planner.tasks')), s: JSON.parse(localStorage.getItem('ren.planner.v2') || '{}'), o: JSON.parse(localStorage.getItem('olympus.plx.review') || 'null') }));
{
  const { c, p } = await phone('08:10', '#daily'); T('in the morning Today carries nothing of it', await p.locator('.plx-review').count() === 0); await c.close();
}
{
  const { c, p } = await phone('21:00', '#daily'); await p.waitForSelector('.plx-review .wc-btn'); const hgt = await p.locator('.plx-review').evaluate((e) => e.offsetHeight); T('from 5 PM the card is there, under 200 px', hgt > 60 && hgt < 200, hgt);
  const was = JSON.stringify((await plan(p)).t); await p.getByRole('button', { name: 'Start', exact: true }).click(); await p.waitForSelector('.rv-marks'); T('opening it changes nothing in his plan', JSON.stringify((await plan(p)).t) === was && (await plan(p)).o === null, (await plan(p)).o);
  await p.locator('.rv-marks button').nth(3).click(); await p.getByRole('button', { name: /Next: 3 loose ends/ }).click(); const cb = await p.locator('.rv-card').boundingBox(); await p.mouse.move(cb.x + 60, cb.y + 60); await p.mouse.down(); await p.mouse.move(cb.x + 100, cb.y + 62, { steps: 4 }); await p.mouse.up(); T('a short drag puts the card back', (await p.locator('.rv-h').innerText()) === '1 of 3');
  await p.mouse.move(cb.x + 60, cb.y + 60); await p.mouse.down(); await p.mouse.move(cb.x + 230, cb.y + 62, { steps: 6 }); await p.mouse.up(); T('a swipe to the right says done', (await p.locator('.rv-h').innerText()) === '2 of 3' && (await plan(p)).o.draft.picks.t1 === 'done', (await plan(p)).o); await p.reload(); await p.waitForSelector('.rv-pick'); T('half an evening survives a reload', (await p.locator('.rv-h').innerText()) === '2 of 3', await p.locator('.rv-h').innerText());
  await p.getByRole('button', { name: 'Move to tomorrow' }).click(); await p.getByRole('button', { name: 'Not now, keep for later' }).click(); await p.getByRole('button', { name: 'Too big' }).click(); await p.getByRole('button', { name: 'Next: tomorrow' }).click(); await p.locator('[role=radio]').first().click(); T('until he closes the day the plan is untouched', JSON.stringify((await plan(p)).t.map((t) => [t.id, t.due, t.done])) === JSON.stringify(JSON.parse(was).map((t) => [t.id, t.due, t.done])));
  await p.getByRole('button', { name: 'Close the day' }).click(); await p.waitForSelector('.rv-end'); let x = await plan(p); const by = (id) => x.t.find((t) => t.id === id);
  T('one tap writes it all: done, tomorrow, later, the evening', by('t1').done && by('t2').due === D(4) && by('t2').top === D(4) && by('t3').status === 'someday' && x.s.reviews.length === 1 && x.o.days[TODAY].mark === 4 && x.o.draft === null, x.o);
  await p.getByRole('button', { name: 'Undo', exact: true }).last().click(); await p.waitForSelector('.rv-steps'); x = await plan(p); T('Undo brings back all of it, the choices too', !by('t1').done && by('t2').due === TODAY && by('t3').due === D(1) && !x.s.reviews.length && !x.o.days[TODAY] && x.o.draft.picks.t1 === 'done', x.o);
  await p.evaluate((h) => { location.hash = h; }, '#x/review/week/' + WS); await p.waitForSelector('.rv-text'); await p.locator('.rv-ideas button').first().click(); await p.getByRole('button', { name: 'Save this review' }).click(); await p.waitForTimeout(200); x = await plan(p); const wk = x.s.reviews.find((r) => r.kind === 'weekly');
  T('the week: saved as the planner\'s own weekly review, its first outcome is next week\'s first priority', wk && wk.day === WS && /Finished 1 task/.test(wk.a.done) && x.s.weeks[D(7)].priorities[0].text === wk.a.next, wk);
  await p.getByRole('button', { name: /^Keep as a win/ }).first().click(); await p.waitForTimeout(100); T('a win is kept with one tap', (await plan(p)).s.wins[0].text === 'Walk');
  await p.evaluate(() => { location.hash = '#x/review/year'; }); await p.waitForSelector('.rv-year canvas'); await p.getByRole('button', { name: 'The day before' }).click(); T('the year reads out a day', /December 9/.test(await p.locator('.rv-info').innerText()) && await p.evaluate(() => document.documentElement.scrollWidth <= 402), await p.locator('.rv-info').innerText()); await c.close();
}
T('no page error', !errs.length, errs); await br.close(); srv.close(); console.log(`\n${n - bad} of ${n} fine`); process.exit(bad ? 1 : 0);
