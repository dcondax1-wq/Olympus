// JARVIS visuals (tools/web_public/jarvis/visuals.js): every answer with a shape gets an exact picture.   node tests/test_jarvis_visuals.mjs   (2 s, no network)
// a. frozen files (tests/fixtures/jarvis30/dec24.json): the kind and the exact numbers of the account, payout, odds and day questions
// b. today's committed files: the expected numbers are read from the files HERE, so a nightly rebuild is not a red
// c. nothing is guessed: no file / no topic / a hands-on order / a private thing = null; the Planner stays private; the AI's tool never leaks it
// d. proportions are true: the marks of layout() are measured; nothing leaves the card at 332 or 402 px; text contrast in both themes
// e. toFigure() gives jarvis-mind.js only what it can draw; follow-ups are questions JARVIS answers
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools', 'web_public'), imp = (p) => import(pathToFileURL(path.join(WEB, 'jarvis', p)).href);
const V = await imp('visuals.js'), NOWM = await imp('now.js'), CON = await imp('connect.js'), ANS = await imp('answers.js'), AST = await imp('assistant.js');
let pass = 0, fail = 0; const check = (n, ok, d) => { if (ok) pass++; else { fail++; console.log('FAIL ' + n + '  -> ' + String(typeof d === 'string' ? d : JSON.stringify(d)).slice(0, 600)); } };
const J = (p) => { try { return JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8')); } catch (_) { return null; } }, SRC = fs.readFileSync(path.join(WEB, 'jarvis', 'visuals.js'), 'utf8');
const store = (o) => ({ getItem: (k) => (o && k in o ? JSON.stringify(o[k]) : null), setItem() { throw new Error('read only'); }, removeItem() { throw new Error('read only'); } });
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b), ALL = [], keep = (v) => { if (v) ALL.push(v); return v; };
let asked = 0; const bank = async (S, tag, L) => { for (const [q, kind, test, reply] of L) { asked++; const v = keep(await S.visualFor(q, reply || {})); check(`${tag} "${q}" -> ${kind}`, kind === null ? v === null : !!v && v.kind === kind && V.valid(v), v); if (v && kind && test) { let ok = false; try { ok = test(v.data, v); } catch (_) { /* red */ } check(`${tag} "${q}": the exact numbers`, ok, v); } } };

/* ------------------------------------------------------------------ a. frozen */
const FX = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'fixtures', 'jarvis30', 'dec24.json'), 'utf8')), T0 = Date.parse('2026-12-25T00:00:00Z');     // Thu Dec 24, 7 PM ET
const frozen = (more) => V.createVisuals({ get: async (p) => FX[p] || null, now: () => T0, live: async () => null, storage: store(), ...(more || {}) }), F = frozen();
const P = (s, n, g, f) => (d) => d.start === s && d.now === n && d.goal === g && d.floor === f, room = (...L) => (d) => same(d.items.map((x) => [x.name, x.value, x.max]), L);
const FIVE = [['Zlarior 50K', 1158.9, 2000], ['ATLAS funded', 546.04, 1000], ['Zlarior 25K #2', 273.82, 1000], ['Rapid EOD 25K', 852.42, 1000], ['Rapid EOD 25K #2', 866.14, 1000]];
await bank(F, 'a.', [
  ['How are my accounts?', 'compare', (d, v) => room(...FIVE)(d) && d.items.filter((x) => x.low).map((x) => x.name).join() === 'Zlarior 25K #2' && /Wed Dec 23, 3:11 PM ET/.test(v.from)],
  ['Which account is in the most danger?', 'compare', (d) => d.items[0].name === 'Zlarior 25K #2' && d.items[0].value === 273.82],
  ["What's the balance on the 50K?", 'path', P(50000, 51238, 53000, 50079.1)],
  ['How much room does Zlarior have?', 'path', P(50000, 51238, 53000, 50079.1)],
  ['How much room does ATLAS have?', 'path', P(0, 429, 1350, -117.04)],
  ['How much room does the 25K #2 have?', 'path', P(25000, 25155, 26500, 24881.18)],
  ['How is the Rapid doing?', 'path', P(25000, 25238, 26500, 24385.58)],
  ['How are the Rapids doing?', 'compare', room(FIVE[3], FIVE[4])],
  ['Which account is closest to passing?', 'compare', (d) => same(d.items[0], { name: 'Zlarior 50K', value: 1238, max: 3000 }) && d.items.length === 4],
  ['How much does each account need to pass?', 'bars', (d) => same(d.items, [['Rapid EOD 25K', 1262], ['Zlarior 25K #2', 1345], ['Rapid EOD 25K #2', 1614], ['Zlarior 50K', 1762]])],
  ['How far is ATLAS from its first payout?', 'path', (d, v) => P(0, 429, 1350, -117.04)(d) && v.title.includes('$921')],
  ['When is the next payout?', 'path', P(0, 429, 1350, -117.04)],
  ['What are the payout steps?', 'steps', (d) => /now \$429/.test(d.items.find((x) => /1,350/.test(x.t)).t) && !d.items.find((x) => /1,350/.test(x.t)).done],
  ['How much of a payout do I keep?', 'split', (d) => same(d.parts.map((x) => x[1]), [140, 60, 50])],
  ['How much of a $1,000 payout do I keep?', 'split', (d) => same(d.parts.map((x) => x[1]), [560, 240, 200])],
  ['What are the odds ATLAS pays out in January?', 'split', (d, v) => same(d.parts.map((x) => x[1]), [39, 11, 50]) && same(d.also.parts.map((x) => x[1]), [9, 32, 59]) && /39/.test(v.title) && /9/.test(v.title)],
  ['What are the odds the 50K passes?', 'split', (d) => d.parts[0][1] === 36 && d.also.parts[0][1] === 6],
  ['What are the chances my accounts pass?', 'compare', (d) => d.items.every((x) => x.max === 100 && x.also != null) && d.items[0].value === 36 && d.items[0].also === 6],
  ['Is trading paused?', 'steps', (d) => d.items.some((x) => /^Tue Jan 5: /.test(x.t))],
  ["What's the next date I need to know?", 'steps', (d) => /^Mon Dec 28: /.test(d.items[0].t)],
  ['When is the next keep-alive trade?', 'steps', (d) => /^Mon Dec 28: .*ATLAS 25K/.test(d.items[0].t) && /^Tue Dec 29: /.test(d.items[1].t)],
  ['What do I do on Monday?', 'day', (d) => d.now === null && d.marks.some((m) => m.t === '15:15')],
  ['What happens on December 31?', 'day', (d) => d.marks.some((m) => m.t === '15:33')],
  ["What's on Wednesday?", 'day', (d) => d.marks.some((m) => m.t === '14:00' && /FOMC/.test(m.label))],
  ['What happens on January 5?', 'steps', (d) => d.items.length === 1],
  ['When is the next big news?', 'steps', (d) => /^Wed Dec 30, 2:00 PM: FOMC/.test(d.items[0].t)],
  ['and the other one', 'path', P(0, 429, 1350, -117.04), { intent: 'n_payout', text: 'ATLAS is $921 from its first payout.' }],
]);
/* the live PC wins over the file while it is fresh */
{ const t = T0 / 1000, S = frozen({ live: async () => ({ has: true, pc: { age: 60, state: 'ok', heardT: t - 60 }, accounts: [{ id: 'lit', balance: 51500, toGo: 1500, room: 1420 }] }) }), v = keep(await S.visualFor("What's the balance on the 50K?", {})); check('a. the live PC beats the file', v && P(50000, 51500, 53000, 50080)(v.data) && /live/.test(v.from), v); }

/* ------------------------------------------------------------------ b. today's committed files */
const R = J('nq/week_review.json'), T1 = Date.parse(`${R.today}T17:00:00Z`), disk = async (p) => J(p), S = V.createVisuals({ get: disk, now: () => T1, live: async () => null, storage: store() });
const gm = J('nq/hubs/gamma.json'), vo = J('nq/hubs/vol.json'), ra = J('nq/hubs/rates.json'), ea = J('nq/hubs/earnings.json'), ev = J('nq/hubs/events.json'), li = J('nq/hubs/liquidity.json'), tw = J('nq/hubs/twin_days.json'), im = J('nq/hubs/intermarket.json'), re = J('nq/hubs/research.json'), rh = J('research/hub.json'),
  md = J('nq/markets_daily.json'), pl = J('business/plan.json'), nw = J('nq/hubs/news.json'), tg = J('nq/hubs/today_grade.json'), dp = J('nq/hubs/dayplan.json'), ld = J('agency/leads/leads.json');
const last = (a) => a[a.length - 1], r2 = (x) => Math.round(x * 100) / 100, wk = R.weeks[0], cl = last(ra.curve), y = (n) => cl[ra.mats.indexOf(n) + 1], fleet = (k) => pl.rows[k].fleet.four.cash_m, rng = /^([\d,]+) pts.*middle half (\d+)-(\d+)/.exec(dp.today.find((x) => /^NY RTH range/.test(x.k)).v);
await bank(S, 'b.', [
  ['How did the bots do this week?', 'week', (d) => same(d.days.map((x) => x.v), wk.days.map((x) => (x.state === 'closed' || x.state === 'future' ? null : r2(x.usd)))) && d.total === wk.totals.usd],
  ['How did last week go?', 'week', (d) => same(d.days.map((x) => x.v), R.weeks[1].days.map((x) => (x.state === 'closed' ? null : r2(x.usd))))],
  ['How did each account do this week?', 'bars', (d) => d.items.find((x) => x[0] === 'Zlarior 50K')[1] === wk.accounts.find((x) => x.id === 'z50k').usd],
  ['How did we do the last 4 weeks?', 'bars', (d) => same(d.items.map((x) => x[1]), R.weeks.slice().reverse().map((w) => r2(w.totals.usd)))],
  ['How did ATLAS do this week?', 'bars', (d) => last(d.items)[1] === wk.accounts.find((x) => x.id === 'atlas25').usd],
  ['Money plan', 'bars', (d) => same(d.items.map((x) => x[1]), [fleet('H1'), fleet('H2'), fleet('REF')])],
  ['How much could I make a month?', 'bars', (d) => d.items[2][1] === fleet('REF')],
  ['Show the money plan by month', 'bars', (d, v) => same(d.items.map((x) => x[1]), pl.rows.H2.fleet.four.months.map((m) => m.cash_mean)) && v.title.includes('bad market')],
  ['Which account makes the most in the money plan?', 'bars', (d) => d.items.some((x) => x[0] === 'Zlarior 50K' && x[1] === pl.rows.H2.accounts.Z50.cash_m)],
  ["What's NQ at?", 'line', (d, v) => last(d.points)[1] === last(md.nq.rows)[4] && /not live/.test(v.from)],
  ['How did NQ do this week?', 'line', (d) => d.points.length === 6],
  ['How has ES been lately?', 'line', (d) => last(d.points)[1] === last(md.es.rows)[4]],
  ['How big are NQ days?', 'bars', (d) => last(d.items)[1] === r2(last(md.nq.rows)[2] - last(md.nq.rows)[3])],
  ['What is the VIX?', 'gauge', (d) => d.value === last(vo.rings.vix)[1] && d.max === Math.max(...vo.rings.vix.map((r) => r[1]))],
  ['What is the VIX at?', 'gauge', (d) => d.value === vo.rings.vix[3][1], { text: `VIX: ${vo.rings.vix[3][1]} (15-20), today.` }],
  ['How has the VIX been lately?', 'line', (d) => d.points.length === vo.rings.vix.length],
  ['How volatile is it?', 'gauge', (d) => d.value === last(vo.rings.vxn)[1] && d.words.includes(`${vo.level.pctl}%`)],
  ['Is gamma positive?', 'gauge', (d) => d.value === last(gm.rows)[1] && d.min === Math.min(...gm.rows.map((r) => r[1]))],
  ['Gamma over time', 'line', (d) => last(d.points)[1] === last(gm.rows)[1]],
  ['Dark pools?', 'gauge', (d, v) => d.value === r2(last(gm.rows)[2] * 100) && v.unit === '%'],
  ['Show me the yield curve', 'line', (d) => same(d.points.map((p) => p[1]), cl.slice(1)) && d.points[0][0] === ra.mats[0]],
  ['What is the 10 year yield?', 'line', (d) => last(d.points)[1] === y('10 Yr')],
  ['Is the curve inverted?', 'line', (d) => last(d.points)[1] === Math.round((y('10 Yr') - y('2 Yr')) * 100)],
  ['How much do earnings move NQ?', 'bars', (d) => ea.cos.every((c) => d.items.some((x) => x[1] === c.abs_pts)) && d.items[0][1] === Math.max(...ea.cos.map((c) => c.abs_pts))],
  ['When does Nvidia report?', 'steps', (d) => d.items.some((x) => /NVIDIA/.test(x.t))],
  ['How much does CPI move NQ?', 'bars', (d) => same(d.items.map((x) => x[1]), ['mv1', 'mv5', 'mv15', 'mv60'].map((k) => nw.kinds.cpi[k].med_pts))],
  ['Which news moves NQ the most?', 'bars', (d) => d.items.length === Object.keys(ev.reactions).length && d.items[0][1] === Math.max(...Object.values(ev.reactions).map((x) => x.m60))],
  ['Where are the key levels?', 'compare', (d) => d.items.length === 6 && d.items.every((x) => li.levels.some((l) => Math.round(l.p_touch * 1000) / 10 === x.value))],
  ['Twin days', 'split', (d) => same(d.parts.map((x) => x[1]), [tw.verdict.bar.up, tw.verdict.bar.down, tw.verdict.bar.flat])],
  ['Trend day or rotation?', 'split', (d) => d.parts[0][1] === Math.round(im.forecast.p.rotation * 1000) / 10],
  ['How big a day is expected?', 'gauge', (d) => d.value === +rng[1].replace(',', '') && d.min === +rng[2] && d.max === +rng[3]],
  ['What research was rejected?', 'bars', (d) => same(d.items.map((x) => x[1]), [re.counts.kept, re.counts.testing, re.counts.rejected])],
  ['What did we test for ATLAS?', 'bars', (d) => d.items[3][1] === rh.items.filter((x) => x.family === 'atlas' && x.status === 'rejected').length],
  ['How did the brain do yesterday?', 'compare', (d) => d.items.reduce((a, x) => a + x.value, 0) === tg.right && d.items.reduce((a, x) => a + x.max, 0) === tg.calls],
  ['Leads by town', 'bars', (d) => d.items[0][1] === Math.max(...ld.towns.map((t) => t.leads))],
]);
/* the maths he asks for: checked against assistant.js's own calculator */
for (const [q, parts] of [['what is 90% of $250', [225, 25]], ['whats 15 percent of 2,300', [345, 1955]], ['20% off $153', [122.4, 30.6]], ['15% tip on $40', [40, 6]], ['what percent of 1000 is 274', [274, 726]], ['274 is what percent of 1000', [274, 726]], ['split $900 3 ways', [300, 300, 300]]]) {
  await bank(S, 'b.', [[q, 'split', (d) => same(d.parts.map((x) => x[1]), parts)]]); }
{ const m = AST.parseMath('90% of $250'); check('b. 90% of $250 is what the calculator says', m && m.value === 225, m); }

/* ------------------------------------------------------------------ c. never a guess, never private, never his hands */
await bank(S, 'c.', ['', 'tell me a joke', 'what is 45*12', '150% of 20', 'How do I turn the bot back on?', 'arm ATLAS', 'Should I buy another eval?', 'raise the size on ATLAS', 'buy 2 MNQ', 'what bills are due', 'any new emails', 'when is my next shift', 'How did we do yesterday?', 'How much money have I really made?', 'who won the world cup', 'remind me about CPI', "what's on my calendar today", 'how is kalshi doing this week'].map((q) => [q, null]));
await bank(S, 'c.', [['Is gamma positive?', null, null, { nodata: true }], ['Is gamma positive?', null, null, { private: true }]]);
{ const E = V.createVisuals({ get: async () => null, now: () => T1, live: async () => null, storage: store() }); for (const q of ['How are my accounts?', 'money plan', 'gamma', 'vix', 'odds', 'this week', 'what do I do on Monday?', 'nq', 'levels', 'payout', 'yield curve', 'research', 'next news']) { const v = await E.visualFor(q, {}); check('c. no file, no picture: ' + q, v === null, v); }
  const B = V.createVisuals({ get: async () => ({ rows: 'x', nq: 7, counts: null, cos: {}, accounts: 3, week: 'no', weeks: [null] }), now: () => T1, live: async () => { throw new Error('x'); }, storage: store() }); for (const q of ['gamma', 'nq', 'accounts', 'research', 'earnings', 'last week', 'vix']) { const v = await B.visualFor(q, {}).catch((e) => e); check('c. a broken file, no picture: ' + q, v === null, v); } }
const lied = await S.visualFor('Is gamma positive?', { text: 'Gamma is 999 bn.' }); check("c. a number in the answer's words never gets in", lied && !JSON.stringify(lied).includes('999'), lied);
const day = R.today, plan = { 'ren.planner.tasks': [{ id: 'a', text: 'Secret dentist call', due: day, done: false }], 'planner.today.v1': { v: 1, day, events: [{ title: 'Secret lunch', start: '12:30', end: '', allDay: false }], tasks: [{ title: 'Secret dentist call', due: day, done: false }] } }, popt = { get: disk, now: () => T1, live: async () => null, storage: store(plan) }, PL = V.createVisuals(popt);
{ const a = await PL.visualFor("what's on my calendar today", {}), b = await PL.visualFor('what tasks are open', {}), n = await PL.visualFor('what is on my calendar tomorrow', {}); check('c. the Planner: his real day, private', a && a.kind === 'day' && a.private === true && a.data.marks[0].t === '12:30' && a.data.now === '12:00', a); check('c. the Planner: his tasks, private', b && b.kind === 'steps' && b.private === true && b.data.items[0].t === 'Secret dentist call', b); check('c. a Planner picture is always private', !n || n.private === true, n);
  for (const q of ['How are my accounts?', 'What should I do today?', "What's the next date I need to know?"]) { const v = await PL.visualFor(q, {}); check('c. nothing private in a public picture: ' + q, v && !v.private && !/Secret/.test(JSON.stringify(v)), v); }
  const K = V.createVisualsPack(popt), r = await K.run('show_visual', { topic: 'my calendar today' }); check('c. the AI only gets "[shown to him]"', r.private === true && r.result === '[shown to him]' && !/Secret/.test(JSON.stringify([r.result, r.text, r.say, r.from])) && r.visual.private, r); }
{ const K = V.createVisualsPack({ get: disk, now: () => T1, live: async () => null, storage: store() }), D = K.defs[0]; check('c. the pack has the contract shape', K.id === 'visuals' && K.defs.length === 1 && D.name === 'show_visual' && D.parameters.required[0] === 'topic' && !D.write);
  check('c. pick: offered for a topic, not for small talk', same(K.pick('how are my accounts'), ['show_visual']) && same(K.pick('tell me a joke'), []));
  const topics = /Topics: ([^.]+)\./.exec(D.description)[1].split(', ').filter((t) => !/^(my |a day)/.test(t)); for (const t of topics) { const r = await K.run('show_visual', { topic: t }); check('c. the AI can ask for: ' + t, r.visual && r.result.shown === true && r.result.numbers && r.from && JSON.stringify(r.result).length < 3000, r); }
  const k = await K.run('show_visual', { topic: 'gamma', kind: 'line' }); check('c. kind is honoured when it exists', k.visual.kind === 'line', k); const no = await K.run('show_visual', { topic: 'my shoe size', kind: 'pie' }); check('c. unknown topic: not shown, no numbers', no.result.shown === false && !no.visual, no); check('c. another tool name', !!(await K.run('x', {})).result.error); }
{ const v = await V.visualFor('How are my accounts?', {}, { get: async (p) => FX[p] || null, now: () => T0, live: async () => null, storage: store() }), w = await V.visualFor('How are my accounts?', {}, F); check('c. visualFor(question, reply, sources) takes readers or an instance', v && same(v, w), v); }

/* the rules it copied are the rules on file; now.js is loaded at the chain's own address (one copy, one cache) */
{ const b = ANS.RULES.b25; check('c. the payout rules are the ones on file', V.PAY.firstAt === b.firstAt && V.PAY.payMin === b.payMin && V.PAY.maxAt === b.maxAt && V.PAY.payMax === b.payMax && V.PAY.simPayouts === ANS.RULES.simPayouts && V.PAY.tax === ANS.RULES.taxRate, V.PAY);
  const chain = fs.readFileSync(path.join(WEB, 'jarvis', 'chain.js'), 'utf8'), ver = (s) => (/now\.js\?v=(\d+)/.exec(s) || [])[1]; check('c. the same now.js address as chain.js', ver(SRC) === ver(chain), [ver(SRC), ver(chain)]); }
const text = JSON.stringify(ALL); check('c. no hidden bot, no account id, no hands-on words in any picture', !/blitz|START_BOT|GO_LIVE|phrase|\d{9,}|@|\b(re-?arm|arm) (it|the|your)\b/i.test(text), text.match(/.{30}(blitz|START_BOT|phrase|\d{9,}|@).{20}/i));
{ const old = (v) => !/ · /.test(v.from) || (/no date/.test(v.from) && !/^MFFU rules on file/.test(v.from)); check('c. every picture says where from and how old', !ALL.some(old), ALL.filter(old).map((v) => [v.title, v.from]));      // the frozen copy of the rules has no date, and the picture says so
  const c = await S.visualFor('How much of a payout do I keep?', {}); check("c. today's rules file is dated", c && !/no date/.test(c.from), c); }
check('c. every description reads as words', ALL.every((v) => V.describe(v).length > 20 && !/undefined|NaN|null|\[object/.test(V.describe(v))), ALL.map((v) => V.describe(v)).find((t) => /undefined|NaN|null|\[object/.test(t)));
check('c. no lookbehind, no outside host, no DOM at load', !/\(\?<[=!]/.test(SRC) && !/https?:\/\//.test(SRC) && !/^\s*(document|window)\./m.test(SRC));

/* ------------------------------------------------------------------ d. proportions, measured on the marks draw() paints */
const near = (a, b, e = 0.02) => Math.abs(a - b) <= e, by = (v, role, w = 402) => V.layout(v, w).marks.filter((m) => m.role === role), mk = (kind, data, unit = '$') => ({ kind, title: 'T', unit, data, from: 'F · now' });
{ const v = mk('bars', { items: [['a', 100], ['b', 50], ['c', 25]] }), b = by(v, 'bar'); check('d. bars: half the number, half the length', near(b[1].w / b[0].w, 0.5) && near(b[2].w / b[0].w, 0.25), b);
  const n = by(mk('bars', { items: [['a', 100], ['b', -50]] }), 'bar'); check('d. bars: a loss goes the other way, same scale', near(n[1].w / n[0].w, 0.5) && near(n[1].x + n[1].w, n[0].x), n);
  const c = await F.visualFor('How are my accounts?', {}), p = by(c, 'part'), w = by(c, 'whole'); check('d. compare: each bar is its part of ITS limit', c.data.items.every((x, i) => near(p[i].w / w[i].w, x.value / x.max)), p);
  const s = await F.visualFor('What are the odds ATLAS pays out in January?', {}), q = by(s, 'part'); check('d. split: 39 : 11 : 50 and 9 : 32 : 59', near(q[0].w / q[1].w, 39 / 11) && near(q[2].w / q[0].w, 50 / 39) && near(q[3].w / q[4].w, 9 / 32), q);
  const a = await F.visualFor('How far is ATLAS from its first payout?', {}), pr = by(a, 'progress')[0], go = by(a, 'goal')[0].p[0][0], fl = by(a, 'floor')[0].p[0][0]; check('d. path: 429 of 1,350, the floor below zero', near(pr.w / (go - pr.x), 429 / 1350) && near((pr.x - fl) / (go - pr.x), 117.04 / 1350) && near(by(a, 'now')[0].x, pr.x + pr.w, 0.5), [pr, go, fl]);
  const l = by(mk('line', { points: [['a', 0], ['b', 10], ['c', 5]] }), 'data')[0].p; check('d. line: halfway is halfway, steps even', near((l[0][1] - l[2][1]) / (l[0][1] - l[1][1]), 0.5) && near(l[1][0] - l[0][0], l[2][0] - l[1][0], 0.01), l);
  const g = by(mk('gauge', { value: 30, min: 10, max: 50, words: 'w' }, ''), 'fill')[0]; check('d. gauge: 30 between 10 and 50 is half', near(g.w / (402 - 28), 0.5), g);
  const k = by(mk('week', { days: [{ d: 'Mon', v: -300, label: '' }, { d: 'Tue', v: 150, label: '' }, { d: 'Wed', v: null, label: '' }] }), 'bar'); check('d. week: twice the loss, twice the bar; nothing for a day without a number', k.length === 2 && near(k[0].h / k[1].h, 2) && near(k[0].y, k[1].y + k[1].h), k);
  const D = mk('day', { now: '12:00', marks: [{ t: '09:00', label: 'a' }, { t: '15:00', label: 'b' }] }, 'ET'), m = by(D, 'mark'), nw2 = by(D, 'now')[0].p[0][0]; check('d. day: noon is halfway from 9 to 3', near(nw2 - m[0].x, m[1].x - nw2, 0.5), [m, nw2]); }
for (const W of [332, 402]) { const bad = []; for (const v of ALL) { const L = V.layout(v, W); for (const m of L.marks) { const wd = m.k === 'text' ? m.t.length * m.s * (m.b >= 600 ? 0.57 : 0.53) : 0, x0 = m.k === 'text' ? m.x - (m.a === 'right' ? wd : m.a === 'center' ? wd / 2 : 0) : m.k === 'line' ? Math.min(...m.p.map((p) => p[0])) : m.k === 'rect' ? m.x : m.x - m.r, x1 = m.k === 'text' ? x0 + wd : m.k === 'line' ? Math.max(...m.p.map((p) => p[0])) : m.k === 'rect' ? m.x + m.w : m.x + m.r, y1 = m.k === 'line' ? Math.max(...m.p.map((p) => p[1])) : m.k === 'rect' ? m.y + m.h : m.y; if (![x0, x1, y1].every(Number.isFinite) || x0 < 4 || x1 > W - 4 || y1 > L.h || (m.k === 'text' && m.s < 11)) bad.push([v.title, m.t || m.role || m.k, x0, x1, y1, L.h]); } } check(`d. ${W} px: nothing leaves the card, no text under 11 px (${ALL.length} pictures)`, !bad.length, bad.slice(0, 4)); }
{ const lum = (h) => { const c = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }, cr = (a, b) => { const [x, z] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (z + 0.05); };
  for (const [n, C] of Object.entries(V.THEMES)) check(`d. ${n}: text 4.5:1, marks 3:1, labels on marks readable`, cr(C.ink, C.bg) >= 4.5 && cr(C.dim, C.bg) >= 4.5 && cr(C.ice, C.bg) >= 3 && cr(C.violet, C.bg) >= 3 && cr(C.onIce, C.ice) >= 4.5 && cr(C.on, C.violet) >= 4.5, C); }

/* draw() paints those marks and nothing else: every text and every number of the layout reaches the canvas */
{ const v = await F.visualFor('How are my accounts?', {}), said = [], ctx = new Proxy({ measureText: (t) => ({ width: String(t).length * 7 }), fillText: (t, x, y) => said.push([t, x, y]) }, { get: (o, k) => (k in o ? o[k] : () => {}), set: (o, k, x) => { if (typeof x !== 'function') o[k] = x; return true; } }), cv = { getContext: () => ctx, style: {}, clientWidth: 402, setAttribute() {} };
  for (const theme of ['dark', 'light']) { said.length = 0; V.draw(cv, v, { theme, width: 402, dpr: 2 }); check(`d. draw(${theme}) writes every label, sharp on a phone`, cv.width === 804 && v.data.items.every((x) => said.some((t) => t[0].includes(x.name))) && said.every((t) => Number.isFinite(t[1]) && Number.isFinite(t[2])), said); } }

/* ------------------------------------------------------------------ e. the 3D page's shapes + the next questions */
for (const v of ALL) { const f = V.toFigure(v), ok = f && (f.kind === 'ring' ? Array.isArray(f.lines) && f.f >= 0 && f.f <= 1 && !!f.cap : f.kind === 'bars' ? f.rows.length > 1 && f.rows.length <= 6 && f.rows.every((x) => x.n && x.t && x.v >= 0) && !!f.cap : f.kind === 'text' && f.lines.length >= 1 && f.lines.every((x) => typeof x === 'string' && x)); check('e. toFigure: ' + v.title, ok, f); }
{ const f = V.toFigure(await F.visualFor('How far is ATLAS from its first payout?', {})); check('e. $921 to go, the ring at 429 of 1,350 (as the page draws it now)', f.lines[0] === '$921' && f.cap === 'to go' && near(f.f, 429 / 1350, 0.001), f);
  const o = V.toFigure(await F.visualFor('What are the odds ATLAS pays out in January?', {})); check('e. both odds on the ring', o.lines[0] === '9–39%' && near(o.f, 0.39, 0.001) && near(o.g, 0.09, 0.001), o); check('e. nothing for nothing', V.toFigure(null) === null && V.toFigure({ kind: 'pie' }) === null && V.layout(null, 300) === null && V.draw(null, null) === null); }
const canAnswer = (q) => !!(NOWM.match(q) || CON.match(q) || ANS.match(q)); const seen = new Set();
for (const q of ['How are my accounts?', 'closest to passing', 'payout steps', 'How much of a payout do I keep?', 'odds the 50K passes', 'this week', 'last 4 weeks', '7-day clocks', 'What do I do on Monday?', 'What should I do today?', 'next dates', 'money plan', 'my tasks', 'nq', 'nq ranges', 'how big a day is expected', 'vix', 'vxn', 'gamma', 'dix', 'yield curve', '10 year yield', 'earnings', 'when does apple report', 'cpi move', 'next news', 'key levels', 'twin days', 'regime', 'brain grade', 'research', 'leads by town']) {
  const L = V.followUps(q, {}); check('e. follow-ups for: ' + q, L.length >= 1 && L.length <= 3 && !L.some((x) => x.toLowerCase() === q.toLowerCase()), L); L.forEach((x) => seen.add(x)); }
for (const q of seen) check('e. JARVIS can answer the follow-up: ' + q, canAnswer(q) || !!(await S.visualFor(q, {})), q);
check('e. no follow-up for small talk', same(V.followUps('tell me a joke', {}), []));
check('there are 60+ questions', asked >= 60, asked);
console.log(`${pass}/${pass + fail} passed (${asked} questions, ${ALL.length} pictures)`); process.exit(fail ? 1 : 0);
