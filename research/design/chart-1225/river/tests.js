// node tests.js : the river is exact (reads the light back from the real page), plans know nothing early, words stay clean
const assert = require('assert'), path = require('path'), fs = require('fs'), C = require('./core.js'); global.window = {}; eval(fs.readFileSync(path.join(__dirname, 'data.js'), 'utf8')); eval(fs.readFileSync(path.join(__dirname, 'plans.js'), 'utf8')); const D = window.RIVER_DATA, P = require('./planner_core.js'), PL = P.open(window.RIVER_PLANS, null); let n = 0; const ok = (c, m) => { n++; assert(c, m); };
for (const [day, S] of Object.entries(D.sessions)) {
  for (const b of S.bars) { ok(b.l <= Math.min(b.o, b.c) && b.h >= Math.max(b.o, b.c), day); const e = C.edge(S.bars, 300, b.t + 150); ok(e.lo === b.l && e.hi === b.h, 'edge = bar'); if (b.cells) ok(Math.abs(b.cells.reduce((a, c) => a + c[1] - c[2], 0) - b.d) <= Math.max(3, b.v * .02), day + ' cells add up to d ' + b.t); }
  for (const tf of [15, 60]) { const G = C.group(S.bars, tf); ok(G.reduce((a, b) => a + b.v, 0) === S.bars.reduce((a, b) => a + b.v, 0)); ok(Math.max(...G.map(b => b.h)) === Math.max(...S.bars.map(b => b.h))); }
  // the forming bar at its close = the recorded bar (the minutes agree with the 5-minute file)
  for (const b of S.bars.filter(b => b.t >= S.mins[0][0] && b.t + 300 <= S.asOf - 300)) { const f = C.barsAt(S, b.t + 299.999).pop(); ok(Math.abs(f.h - b.h) < .3 && Math.abs(f.l - b.l) < .3 && Math.abs(f.c - b.c) < .3, day + ' ' + C.hm(b.t) + ' minutes vs bar ' + [f.h, b.h, f.l, b.l, f.c, b.c]); }
  // two independent runs of ATLAS's level rule agree: the shared planner and the engine's own code (tools/build_data.py)
  for (const t of S.trades) { const m = PL.day(day, S.asOf + S.off).filter(m => m.kind === 'sr' && m.tOn)[0]; ok(m && m.entry === t.in && m.stop === t.stop && m.target === t.target && m.tOn - 1 - S.off === t.tIn, day + ' planner vs engine'); }
  // nothing early: bars and plans at T do not change when the rest of the day is cut away
  for (let T = S.mins[0][0] + 60; T < S.mins[0][0] + 36000; T += 1237) { const cut = { ...S, bars: S.bars.filter(b => b.t < T), mins: S.mins.filter(m => m[0] < T) }, doc = JSON.parse(JSON.stringify(window.RIVER_PLANS)); doc.days[day].mock.forEach(m => { m.steps = m.steps.filter(z => z.t <= T + S.off); }); doc.days[day].mock = doc.days[day].mock.filter(m => m.steps.length); const P2 = P.open(doc, null);
    const f = (s, pl) => C.plansAt(s, T, C.barsAt(s, T), pl).map(p => [p.id, p.state, p.entry, p.stop, p.target, p.near, C.words(p)]); assert.deepStrictEqual(f(S, PL), f(cut, P2), day + ' looks ahead at ' + C.hm(T)); n++;
    for (const p of C.plansAt(S, T, C.barsAt(S, T), PL)) { ok(!(p.ready && C.alive(p) && Math.abs(p.entry - p.stop) > 80.01), day + ' open channel with a stop its rules forbid ' + p.id); ok(p.s * (p.entry - p.stop) > 0 && p.s * (p.target - p.entry) > 0); ok(!/NaN|undefined|null|BLITZ|\u2014/.test(C.words(p).join() + C.histWords(p.hist)), C.words(p).join()); } }
}
(async () => { const { chromium } = require('playwright'), b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const [w, h, d, s] of [[402, 874, 2, 'plan'], [1440, 900, 1, 'wide']]) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: d }), errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + path.join(__dirname, 'index.html') + '?s=' + s + '&t=11'); await p.waitForFunction('window.riverReady');
    const r = await p.evaluate(() => { const A = look.app, V = look.view; A.frozen = true; look.frame(0); return look.probe(); });
    ok(errs.length === 0, errs.join()); ok(r.edges.length > 15, 'edges read ' + r.edges.length); for (const e of r.edges) ok(Math.abs(e.err) <= 1, w + ' edge off by ' + e.err + ' px at ' + e.what); ok(r.levels.length > 0, 'levels'); for (const l of r.levels) ok(Math.abs(l.err) <= 1, w + ' level off by ' + l.err);
    console.log(w + 'x' + h, 'edges read', r.edges.length, 'worst', Math.max(...r.edges.map(e => Math.abs(e.err))).toFixed(2), 'px; levels', r.levels.length, 'worst', Math.max(...r.levels.map(e => Math.abs(e.err))).toFixed(2), 'px');
    const t = await p.evaluate(() => [...document.querySelectorAll('button,select,#say,#hist,#mock,#words,#ttl')].map(e => { const c = getComputedStyle(e), q = e.getBoundingClientRect(); return [e.id || e.textContent, parseFloat(c.fontSize), q.left, q.right, q.top, q.bottom]; }));
    for (const q of t) { ok(q[1] >= 13, q[0] + ' text ' + q[1]); ok(q[2] >= -1 && q[3] <= w + 1 && q[5] <= h + 1, q[0] + ' off screen'); ok(!(q[2] < 64 && q[4] < 64), q[0] + ' in the empty corner'); }
    ok(await p.evaluate(() => document.getElementById('mock').textContent === 'Mock-up. Trading is off.')); await p.close(); }
  await b.close(); console.log('ALL OK', n, 'checks'); })().catch(e => { console.error('FAIL', e.message); process.exit(1); });
