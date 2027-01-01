/* Goal roads (renaissance/plx/goals*.js, wave 12-26): the numbers on made-up goals, then the part in the workshop page.
 *   node tests/test_w26_p-goals.mjs        under 30 s, no network (requests off the local port are refused); --core = numbers only, no browser */
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../tools/web_public'), REN = path.join(WEB, 'renaissance');
const K = await import(path.join(REN, 'plx/goals-core.js')), C = await import(path.join(REN, 'plancore.js'));
let good = 0; const bad = []; const T = (name, ok, info) => { if (ok) { good++; console.log('[PASS] ' + name); } else { bad.push(name); console.log('[FAIL] ' + name + '  -> ' + JSON.stringify(info === undefined ? null : info).slice(0, 500)); } };
const D = '2026-12-26', ms = (d) => new Date(d + 'T12:00').getTime(), eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const ctx = (o) => ({ projects: [], fin: [], paid: null, accts: {}, links: {}, log: {}, money: { income: [] }, day: D, ...o, tasks: C.normTasks(o.tasks || []), goals: (o.goals || []).map((g) => C.normGoal(g)) });
const G = (o) => ({ id: 'g', title: 'A goal', level: 'quarter', created: '2026-11-26', deadline: '2027-01-25', ...o });
const G0 = C.normGoal(G({ metric: 'number', cur: 1, goal: 4 }));
const all = (o) => { const X = ctx(o), g = X.goals[0], R = K.road(g, X, C); return { X, g, R, m: R.m, p: K.pace(R), n: K.needed(R), f: K.forecast(g, R, X, C) }; };

/* ------------------------------------------------------------------ reading a target out of his words */
T('target: $ and counts are read, rhythms and years are not', eq(K.readTarget('Save $3,000'), { usd: true, n: 3000, per: 'total' }) && K.readTarget('$5k a month').per === 'month' && K.readTarget('$5k a month').n === 5000 && eq(K.readTarget('First 5 website clients'), { usd: false, n: 5, unit: 'clients' }) && K.readTarget('Train 4 times a week') === null && K.readTarget('Be ready in 2027 for it') === null && K.readTarget('') === null);

/* ------------------------------------------------------------------ pace: straight line, said as such */
{ const a = all({ goals: [G({ metric: 'number', cur: 1, goal: 4, unit: 'clients' })] });
  T('road: half the time used, a quarter done = behind; what it takes is said in clients and weeks', Math.round(a.R.time) === 50 && a.R.pct === 25 && a.p.word === 'Behind' && a.n.text === 'About 1 client a week gets you there', [a.R.time, a.p, a.n]);
  const b = all({ goals: [G({ metric: 'number', cur: 3, goal: 4, unit: 'clients' })] }); T('road: three quarters done at half time = ahead', b.p.word === 'Ahead' && b.n.text === 'About 1 client every 4 weeks gets you there', [b.p, b.n]);
  const c = all({ goals: [G({ metric: 'number', cur: 1, goal: 4, deadline: '2026-12-20' })] }); T('road: a date that passed says how late', c.p.word === '6 days late' && c.n === null, c.p);
  const d = all({ goals: [G({ created: D })] }); T('road: no measure = no pace, no need, no forecast', d.R.pct === null && d.p === null && d.n === null && d.f === null);
  const e = all({ goals: [G({ metric: 'number', cur: 1, goal: 4, created: '2026-12-25' })] }); T('road: on its second day nobody is behind', e.p.word === 'Just started', e.p);
  const f = all({ goals: [G({ metric: 'number', cur: 2, goal: 4, deadline: '' })] }); T('road: no date = no invented one', f.R.time === null && f.p.word === 'No date' && f.n === null); }

/* ------------------------------------------------------------------ forecast: only on dated steps, and it says which */
{ const step = (d, i) => ({ id: 't' + i, text: 'Step ' + i, goal: 'g', done: !!d, doneAt: d ? ms(d) : 0, created: ms('2026-11-26') });
  const two = all({ goals: [G({ metric: 'tasks' })], tasks: ['2026-12-01', '2026-12-10', '', ''].map(step) });
  T('forecast: two steps are too few and it says so', two.f.ok === false && /2 finished steps in 30 days. It takes 3 over 14 days/.test(two.f.why), two.f);
  const six = all({ goals: [G({ metric: 'tasks' })], tasks: ['2026-12-01', '2026-12-05', '2026-12-10', '2026-12-15', '2026-12-20', '2026-12-24', '', '', ''].map(step) });
  T('forecast: six steps in 30 days, three left = about two weeks on, as a range, with its ground', six.f.ok && six.f.from <= C.addDays(D, 15) && six.f.to >= C.addDays(D, 15) && six.f.from > D && six.f.why === 'Estimate from 6 finished steps in 30 days.' && six.f.verdict === 'before your date', six.f);
  const quick = all({ goals: [G({ metric: 'tasks', created: '2026-12-20' })], tasks: ['2026-12-21', '2026-12-22', '2026-12-23', ''].map(step) }); T('forecast: three steps in six days are too soon', quick.f.ok === false, quick.f);
  const log = { g: [['2026-10-01', 0], ['2026-10-05', 1], ['2026-10-09', 2], ['2026-10-20', 3]] }, still = all({ goals: [G({ metric: 'number', cur: 3, goal: 9, created: '2026-10-01' })], log });
  T('forecast: nothing moved for four weeks = no date is given', still.f.ok === false && still.f.still === true, still.f);
  const none = all({ goals: [G({ metric: 'number', cur: 3, goal: 9 })] }); T('forecast: a number without a record gives none', none.f.ok === false && /0 changes/.test(none.f.why) && !/NaN|undefined/.test(none.f.why), none.f); }
{ const w = K.whatIf(K.road(G0, ctx({ goals: [G0] }), C), ctx({ goals: [G0] }), C); T('what if: twice as much a week = half the time', w.land(1).day === '2027-01-16' && w.land(0.5).day === '2027-02-06' && w.land(1).ok && !w.land(0.5).ok, w); }
{ const old = all({ goals: [G({ created: '', metric: 'tasks' })], tasks: [{ id: 'a', text: 'x', goal: 'g', created: 5 }] }); T('road: a goal without a first day starts today, never in 1970, and is not called behind', old.R.start === D && old.p.word === 'Just started', [old.R.start, old.p]); }
{ let L = {}; const L1 = K.record(L, [['g', 2]], '2026-12-01'); T('record: a new number is kept, the same one costs nothing', eq(L1, { g: [['2026-12-01', 2]] }) && K.record(L1, [['g', 2]], '2026-12-05') === L1 && K.record(L1, [['g', null]], D) === L1);
  const L2 = K.record(K.record(L1, [['g', 5]], '2026-12-05'), [['g', 3]], '2026-12-05'), L3 = K.record(L2, [['g', 2]], '2026-12-05'); T('record: a typing mistake put right on the same day leaves no step', eq(L2.g, [['2026-12-01', 2], ['2026-12-05', 3]]) && eq(L3.g, [['2026-12-01', 2]]), [L2, L3]); }

/* ------------------------------------------------------------------ $ goals on real numbers */
{ const inc = (L) => ({ income: L.map(([date, usd, src], i) => ({ id: 'i' + i, date, usd, src: src || 'mercury' })) }), link = (per) => ({ g: { k: 'income', src: 'mercury', per, goal: 1000, from: '2026-11-26' } });
  const no = all({ goals: [G({ metric: 'number', goal: 1000 })], links: link('total') }); T('$: nothing entered = not known, never $0 of it', no.m.pct === null && no.m.need === 'money' && /Not known yet/.test(no.m.text), no.m);
  const a = all({ goals: [G({ metric: 'number', goal: 1000 })], links: link('total'), money: inc([['2026-11-01', 900], ['2026-12-01', 100], ['2026-12-08', 100], ['2026-12-20', 200], ['2026-12-21', 500, 'job'], ['2027-01-05', 700]]) });
  T('$: counts from its first day to today, only that kind of income', a.m.cur === 400 && a.m.pct === 40 && a.f.ok && /3 income entries/.test(a.f.why), [a.m, a.f]);
  const M = all({ goals: [G({ metric: 'number', goal: 1000, deadline: '2027-12-31' })], links: link('month'), money: inc([['2026-09', 200], ['2026-10-03', 400], ['2026-11-09', 600], ['2026-12-10', 50]]) });
  T('$ a month: the best month leads, a started month does not drag the forecast', M.m.cur === 600 && M.f.ok && M.f.from.slice(0, 7) === '2027-01' && /3 full months grew by about \$200/.test(M.f.why), [M.m.text, M.f]);
  const down = all({ goals: [G({ metric: 'number', goal: 1000 })], links: link('month'), money: inc([['2026-09-02', 500], ['2026-10-03', 400], ['2026-11-09', 300]]) }); T('$ a month: shrinking income gives no landing date', down.f.ok === false, down.f);
  const s = all({ goals: [G({ metric: 'acct:lit' })], accts: { lit: { profit: 300, goal: 3000 } } }); T('$: trading money gets no pace, no weekly amount, no forecast, no slider', [s, all({ goals: [G({ metric: 'payouts', goal: 1000 })], paid: 100 })].every((q) => q.m.pct === 10 && q.p === null && q.n === null && q.f === null && K.whatIf(q.R, q.X, C) === null && K.ladder(q.g, q.X, C).every((x) => x.mark == null)));
  T('$: account profit is always called simulated', s.m.sim && /simulated/.test(s.m.text) && /Simulated/.test(s.m.from) && s.m.pct === 10, s.m);
  const f = all({ goals: [G({ metric: 'money', fin: 'f1' })], fin: [{ id: 'f1', label: 'Fund', target: 3000, saved: 900 }] }); T('$: a savings goal in Money is followed', f.m.cur === 900 && f.m.goal === 3000 && f.m.usd, f.m); }

/* ------------------------------------------------------------------ the next step, the rungs, the cut */
{ const goals = [G({ next: 'Call the printer' }), { id: 'k', title: 'This week', level: 'week', parent: 'g', deadline: '2026-12-27' }];
  T('next: his own words when no task is linked', K.nextStep(ctx({ goals }).goals[0], ctx({ goals }), C).kind === 'words');
  const X = ctx({ goals, tasks: [{ id: 'a', text: 'Later', goal: 'g', due: '2027-01-10' }, { id: 'b', text: 'Sooner', goal: 'k', due: D }, { id: 'c', text: 'Waits', goal: 'g', status: 'waiting' }, { id: 'd', text: 'Blocked', goal: 'g', prio: 1, deps: ['a'] }, { id: 'e', text: 'Past', goal: 'g', due: '2027-04-02' }] }), g = X.goals[0];
  T('next: a task of the goal under it counts; waiting and blocked ones never', K.nextStep(g, X, C).id === 'b' && K.nextStep(g, X, C).today, K.nextStep(g, X, C));
  T('next: the same words as a task on the list is that task', K.nextStep(C.normGoal(G({ next: 'pay rent' })), ctx({ goals: [G()], tasks: [{ id: 'z', text: 'Pay rent', due: D }] }), C).id === 'z');
  const L = K.ladder(g, X, C), at = (id) => (L.find((r) => r.items.some((x) => x.id === id)) || {}).key; T('rungs: today, this week, January; the finish last; nothing twice', at('b') === 'today' && at('k') === 'week' && at('a') === '2027-01' && L[L.length - 1].end && new Set(L.flatMap((r) => r.items.map((x) => x.kind + x.id))).size === L.flatMap((r) => r.items).length, L.map((r) => [r.key, r.items.map((x) => x.id)]));
  const cut = K.cut(C.normGoal(G({ metric: 'number', cur: 0, goal: 6, unit: 'clients', deadline: '2027-06-30' })), ctx({ goals: [G({ metric: 'number', cur: 0, goal: 6, unit: 'clients', deadline: '2027-06-30' })] }), C); T('cut: one line a month, growing, none past the date', cut.length === 5 && cut[0].day === '2027-01-31' && cut[0].text === 'Reach 1 client' && cut.every((r) => r.day < '2027-06-30'), cut);
  const loop = ctx({ goals: [{ id: 'x', title: 'X', level: 'year', parent: 'y' }, { id: 'y', title: 'Y', level: 'quarter', parent: 'x' }] }); T('two goals that point at each other do not hang it', K.roads(loop, C, '').list.length === 2 && K.family(loop.goals[0], loop).ids.size === 2);
  T('roads: the main goal first, a weekly goal under a bigger one has no road of its own', eq(K.roads(ctx({ goals: [...goals, { id: 'q', title: 'Q', level: 'year' }] }), C, 'q').list.map((x) => x.id), ['q', 'g'])); }

{ const X = ctx({ goals: [G({ deadline: '2027-02-15', milestones: [{ text: 'a', due: '2027-01-15' }] }), { id: 'q', title: 'Q', level: 'year', deadline: '2029-01-01' }, { id: 'n', title: 'N', level: 'year' }] }), k = K.calendar(X.goals, X, C);
  T('calendar: 13 months at most, a later date runs off its edge, undated goals stay out', k.months.length === 13 && k.rows.length === 2 && k.rows[1].open && !k.rows[0].open && k.rows[0].stops[0].at > k.today && k.rows[0].stops[0].at < k.rows[0].to && K.calendar(X.goals.slice(0, 1), X, C) === null, k); }

/* ------------------------------------------------------------------ the page */
if (!process.argv.includes('--core')) {
  const { chromium } = createRequire(import.meta.url)('./_still.cjs'), TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
  const srv = http.createServer((q, r) => { const f = path.join(WEB, path.normalize(q.url.split('?')[0])); if (!f.startsWith(WEB) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(r); });
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`, br = await chromium.launch();
  const c = await br.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, reducedMotion: 'reduce', timezoneId: 'America/New_York' }), p = await c.newPage(), errs = [];
  await c.route('**/*', (r) => (r.request().url().startsWith(base) ? r.continue() : r.abort())); p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/ERR_FAILED/.test(m.text())) errs.push(m.text()); });
  const ready = () => p.waitForFunction(() => window.PLX_READY && window.PLX_READY(), null, { timeout: 12000 }), open = async (h, r) => { await p.goto(`${base}/renaissance/plx/dev.html?m=goals&panel=0&now=2026-12-26T09:30&r=${r}${h}`); await ready(); await p.waitForTimeout(250); };
  const plan = () => p.evaluate(() => localStorage.getItem('ren.planner.tasks') + localStorage.getItem('ren.planner.v2')), st = () => p.evaluate(() => ({ s: JSON.parse(localStorage.getItem('ren.planner.v2')), t: JSON.parse(localStorage.getItem('ren.planner.tasks')) }));
  try {
    await open('#goals', 1); const w0 = await plan();
    const tile = await p.evaluate(() => { const e = document.querySelector('[data-mod="goals"]'); return { h: e.offsetHeight, t: e.textContent }; }); T('Goals page: one small folded tile that names the next step', tile.h <= 60 && /Next: /.test(tile.t), tile);
    await open('#x/goals', 2); await open('#x/goals/g1', 3); T('opening the pages changes nothing in his plan', (await plan()) === w0);
    T('the road is drawn and its words do not lie on each other', await p.evaluate(() => { const b = [...document.querySelectorAll('.gr-w')].map((e) => e.getBoundingClientRect()); return document.querySelector('.gr-scene canvas').width > 300 && b.length >= 2 && b.every((x, i) => x.left >= 12 && x.right <= innerWidth - 12 && b.every((y, j) => i === j || x.right <= y.left || y.right <= x.left || x.bottom <= y.top + 2 || y.bottom <= x.top + 2)); }));
    await p.evaluate(() => scrollTo(0, 900)); await p.waitForTimeout(150); T('the next step stays in view while he scrolls', await p.evaluate(() => { const r = document.querySelector('.gr-stick').getBoundingClientRect(); return r.top >= 40 && r.bottom <= innerHeight; }));
    await p.click('text=Update'); await p.click('[aria-label="More"]'); await p.click('#sheet >> text=Save'); await p.waitForTimeout(700); T('his number goes up by one and the page follows', (await st()).s.goals.find((g) => g.id === 'g1').cur === 2 && /2of 5 clients/.test((await p.textContent('.gr-now')).replace(/\s*Update/, '')), await p.textContent('.gr-now'));
    await p.click('#toast button'); await p.waitForTimeout(700); T('Undo takes it back', (await st()).s.goals.find((g) => g.id === 'g1').cur === 1 && /^1/.test(await p.textContent('.gr-now')));
    await p.click('text=Cut it into months'); await p.click('text=Add these milestones'); await p.waitForTimeout(700); const m = (await st()).s.goals.find((g) => g.id === 'g1').milestones; T('cut into months: milestones with dates, none past the goal', m.length >= 2 && m.every((x) => x.due && x.due < '2027-03-26' && /^Reach/.test(x.text)), m);
    await p.click('text=Change what counts'); await p.click('text=All income you entered'); await p.fill('#sheet input[aria-label="Target"]', '2,000'); await p.click('text=Follow it'); await p.waitForTimeout(700); T('$: linked to income with nothing entered = not known, with the way to Money', /Not known/.test(await p.textContent('.gr-now')) && (await p.$('a[href="money.html"]')) !== null);
    await p.evaluate(() => localStorage.setItem('ren.money.v1', JSON.stringify({ kind: 'olympus-money-entries', v: 1, income: [{ id: 'i1', date: '2026-12-26', src: 'mercury', label: 'x', usd: 500 }] }))); await p.waitForTimeout(900); T('$: an entry in Money moves the road by itself', /\$500of \$2,000/.test(await p.textContent('.gr-now')), await p.textContent('.gr-now'));
    await open('#x/goals/g2', 4); await p.click('.gr-stick >> text=Write it'); await p.fill('#grAdd', 'Pack the gym bag'); await p.press('#grAdd', 'Enter'); await p.waitForTimeout(700); T('no next step: written on the spot, linked and on today', (await st()).t.some((t) => t.text === 'Pack the gym bag' && t.goal === 'g2') && /Pack the gym bag/.test(await p.textContent('.gr-stick')));
    await p.click('.gr-stick .wc-check'); await p.waitForTimeout(1100); T('ticked off: done in the plan, the road moves', (await st()).t.find((t) => t.text === 'Pack the gym bag').done && !/Pack/.test(await p.textContent('.gr-stick')));
    await open('#x/goals/nothere', 5); T('a goal that is gone says so and shows the others', /not on this phone/.test(await p.textContent('.plx-goals')) && (await p.$$('.gr-card')).length > 0);
    T('no fault, no error', errs.length === 0 && (await p.evaluate(() => PLX_CHECK().length)) === 0, [errs, await p.evaluate(() => PLX_CHECK().map((x) => x.t))]);
  } catch (e) { T('the page run finished', false, String(e).slice(0, 400)); }
  await br.close(); srv.close();
}
console.log(`\n${good} passed, ${bad.length} failed`); process.exit(bad.length ? 1 : 0);
