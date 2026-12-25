/* node test_exact.js: the page's own numbers against the data files and against ghosts.py */
const fs = require('fs'), path = require('path'), R = f => path.join(__dirname, f), ROOT = R('../../../../..'); global.window = global;
for (const f of ['library', 'days', 'plans', 'score']) require(R(f + '.js'));
const G = require(R('core.js')), PC = require(R('planner_core.js')); let bad = 0; const ok = (n, a, b, tol = 0) => { const y = typeof a === 'number' ? Math.abs(a - b) <= tol : a === b; if (!y) bad++; console.log(y ? 'ok  ' : 'BAD ', n, a, b); };
(async () => {
  const lib = await G.library(GHOST_LIB), P = PC.open(GHOST_PLANS.doc, GHOST_PLANS.state), chk = JSON.parse(fs.readFileSync(R('check.json'))), D = {};
  for (const d of GHOST_DAYS.order) D[d] = new G.Day(d, GHOST_DAYS.days[d], P, lib.shown[d]);
  const csv = new Map(fs.readFileSync(path.join(ROOT, 'data/NQ_5m.csv'), 'utf8').trim().split('\n').slice(-9000).map(l => { const q = l.split(',').map(Number); return [q[0], q]; }));
  let seed = 7; const rnd = n => (seed = seed * 16807 % 2147483647) % n;
  for (let j = 0; j < 10; j++) { const d = D[GHOST_DAYS.order[j % 5]], b = d.b5[rnd(d.b5.length)], q = csv.get(d.t0 + b.i * 300), f = rnd(4), v = [b.o, b.h, b.l, b.c][f]; ok(`${d.day} ${G.clock(b.i * 5)} ${'open high low close'.split(' ')[f]}`, v, q[f + 1]); }
  const strip = JSON.parse(fs.readFileSync(path.join(ROOT, 'tools/web_public/nq/of_strip.json'))); for (const j of [0, 12, 40]) { const s = strip.bars[j], [h, m] = s.t.split(':').map(Number), b = D[strip.day].by[(h * 60 + m + 360) / 5]; ok(`bought ${s.t}`, b.bought, s.cells.reduce((a, c) => a + c[1], 0)); ok(`sold ${s.t}`, b.sold, s.cells.reduce((a, c) => a + c[2], 0)); }
  let same = 0, all = 0, late = 0; for (const key in chk) { const [d, k] = key.split(' '), c = G.cast(lib, d, D[d].close, +k, D[d].norm); c.list.forEach((g, i) => { all++; const mv = G.at(lib, c, g, G.NB - 1, 0); if (g.day === chk[key][i][0] && Math.abs(mv - chk[key][i][2]) < .06) same++; if (g.day >= d) late++; }); }
  ok('ghosts equal to ghosts.py', same, all); ok('ghosts from the same day or later', late, 0);
  const d = D['2026-12-23'], cut = [...d.close]; for (let i = 198; i < cut.length; i++) cut[i] = 1; const a = G.cast(lib, d.day, d.close, 198, d.norm), b = G.cast(lib, d.day, cut, 198, d.norm); ok('future bars removed, same ghosts', JSON.stringify(a.list) === JSON.stringify(b.list), true);
  console.log(bad ? `FAILED ${bad}` : 'ALL PASS'); process.exit(bad ? 1 : 0);
})();
