/* node test_plans.js : the drawing says what the plan lane's file says, second by second, and never earlier. */
require('./data.js'); const G = require('./core.js'), PL = require('./planner_core.js'), open = require('./plans.js'), doc = globalThis.GRAIN_DATA.plan; let bad = 0, n = 0;
const ok = (c, w) => { n++; if (!c && bad++ < 10) console.log('FAIL', w); }, src = require('./src/mockups.json'), P = PL.open(src, null), O = open(doc);
for (const d in GRAIN_DATA.days) {
  const D = G.buildDay(GRAIN_DATA.days[d]), M = O.list(D), all = P.day(d).filter(q => !q.tEnd || q.tEnd - D.day.utc > D.t0); ok(M.length === all.length, d + ' every plan still open after 9:30');
  for (let T = D.t0; T < D.t1; T += 7) {
    const real = new Map(P.day(d, T + D.day.utc).map(q => [q.id, q])), mine = O.at(D, T, D.path.at(T));
    for (const o of mine) {
      const q = real.get(o.m.id), early = o.m.tHit && T >= o.m.tHit && T < o.m.tEnd; ok(q, 'shown before it is known ' + o.m.id);
      if (!early) ok(o.state === q.state && o.say === q.when && o.entry === q.entry && o.stop === q.stop && o.target === q.target && o.risk === q.risk && o.win === q.win && o.hist.won === q.hist.won && o.hist.n === q.hist.n, `${d} ${o.m.id} at ${T}`);
      else { const x = o.m.final; ok(G.extreme(D, o.m.tOn, T, -o.dr) * o.dr >= x.target * o.dr || G.extreme(D, o.m.tOn, T, o.dr) * o.dr <= x.stop * o.dr, 'ended before price got there ' + o.m.id); }
      if (o.swept) ok(o.dr * (G.extreme(D, o.m.tCross, T, o.dr) - o.level) < 0, 'swept without a sweep ' + o.m.id);
    }
  }
  console.log(d, M.map(m => `${m.id} ${m.end}`).join(', '));
}
console.log(bad ? 'FAILED ' + bad : 'PASS', n, 'checks'); process.exit(bad ? 1 : 0);
