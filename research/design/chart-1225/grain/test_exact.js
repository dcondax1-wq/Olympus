/* node test_exact.js : specks per bar and side = contracts / contracts-per-speck within one; prices within 1 px; no landing early. */
require('./data.js'); const G = require('./core.js'); const S = globalThis.GRAIN_DATA; let bad = 0, n = 0;
const ok = (c, w) => { n++; if (!c) { bad++; if (bad < 20) console.log('FAIL', w); } };
for (const d in S.days) {
  const t = Date.now(), D = G.buildDay(S.days[d]); console.log(d, 'atoms', D.N, 'of', D.atom, 'contracts, total', D.total, (Date.now() - t) + ' ms');
  ok(D.N >= 150000 && D.N <= 250000, 'atom count');
  let worst = 0, worstC = 0;
  G.TF.forEach((tf, k) => {
    const real = new Map(), cell = new Map();
    for (const b of D.bars) for (const c of b.cells) for (const s of [0, 1]) { const id = Math.floor(b.t / tf / 60) + '|' + s, v = s ? c[1] : c[2]; real.set(id, (real.get(id) || 0) + v); const ci = id + '|' + c[0]; cell.set(ci, (cell.get(ci) || 0) + v); }
    for (const con of G.STEPS) {
      if (con % D.atom) continue; const K = con / D.atom, cnt = new Map(), cc = new Map(), seen = new Set();
      for (let i = 0; i < D.N; i++) {
        const g = D.u16[i * 10 + k * 3], c = D.u16[i * 10 + k * 3 + 1]; if (!G.isRep(g, K)) continue;
        const b = D.bars[D.f32[i * 4 + 1] / 300], s = D.f32[i * 4 + 3] > 0 ? 1 : 0, id = Math.floor(b.t / tf / 60) + '|' + s, px = D.f32[i * 4] + D.p0, ci = id + '|' + px;
        cnt.set(id, (cnt.get(id) || 0) + 1); cc.set(ci, (cc.get(ci) || 0) + 1);
        const q = G.slot(g, c, K, 4, 12); const key = ci + '|' + q.j; if (seen.has(key)) ok(0, 'two specks in one place ' + key); seen.add(key);
      }
      for (const [id, v] of real) { const e = Math.abs((cnt.get(id) || 0) - v / con); worst = Math.max(worst, e); ok(e <= 1, `${d} ${tf}m x${con} ${id} off ${e}`); }
      if (tf === 5) for (const [id, v] of cell) { const e = Math.abs((cc.get(id) || 0) - v / con); worstC = Math.max(worstC, e); ok(e <= 1.5, `cell ${id} x${con} off ${e}`); }
    }
  });
  console.log('  worst miss per bar and side', worst.toFixed(3), 'specks; per price step', worstC.toFixed(3));
  // every speck stays inside its own 2-point step, and the step's specks centre on its true middle
  for (const H of [4, 9, 14, 30, 60]) for (let m = 1; m < 12; m++) for (let j = 0; j < 80; j++) { const q = G.slot(j, 0, 1, m, H); ok(Math.abs(q.dy) + q.p * .43 <= H / 2 + .5, `inside H${H} m${m} j${j} ${q.dy}`); }
  let early = 0; for (let i = 0; i < D.N; i++) { const b = D.f32[i * 4 + 2], b0 = D.f32[i * 4 + 1]; if (b < b0 || b >= b0 + 300) early++; } ok(!early, 'landing outside its bar ' + early);
  D.bars.forEach(b => { const g = G.barsAt(D, 5, b.t + 300).pop(); ok(g.o === b.o && g.h === b.h && g.l === b.l && g.c === b.c, 'ohlc'); const L = G.barsAt(D, 5, b.t + 299.6).pop(); ok(Math.abs(L.h - b.h) < .3 && Math.abs(L.l - b.l) < .3, 'path ends at the bar ' + b.t + ' ' + [L.h, b.h, L.l, b.l]); });
}
console.log(bad ? 'FAILED ' + bad : 'PASS', n, 'checks'); process.exit(bad ? 1 : 0);
