// Wave 12-26, lane d-local: the two website-agency hubs (localmap, closemath). No network, no browser. Run: node tests/test_w26_d-local.mjs
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import * as L from '../tools/web_public/renaissance/hubs/localcore.js';
import * as C from '../tools/web_public/renaissance/hubs/closecore.js';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools/web_public');
const rd = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8'), J = (p) => JSON.parse(rd(p));
let n = 0; const ok = (name, f) => { f(); n++; console.log('ok  ' + name); };
const M = J('tools/web_public/nq/hubs/localmap.json'), K = J('tools/web_public/nq/hubs/closemath.json');

ok('localmap file: counts only, no business name, phone, email or street', () => {
  const s = rd('tools/web_public/nq/hubs/localmap.json');
  assert.ok(s.length < 200000); assert.ok(!/@|\(\d{3}\)|\d{3}[-.]\d{3}[-.]\d{4}|"(name|phone|email|street|address)":"[^"]*\d{3}/.test(s));
  for (const c of M.grid) assert.ok(c.length === M.cols.length && c.every((x) => Number.isInteger(x) && x >= 0));
  assert.ok(M.towns.every((t) => /^[A-Za-z .'-]*$/.test(t)));
});
ok('localmap: every light is counted once, and each trade adds up', () => {
  assert.equal(L.total(M, 'all'), M.n); assert.equal(M.n + M.off_map, M.steps.callable); assert.equal(L.total(M, 'down'), M.down);
  for (const t of M.trades) assert.equal(L.total(M, t.id), t.all);
  for (const c of M.grid) assert.ok(L.inCell(M, c, 'down') <= L.inCell(M, c, 'all'));
});
ok('localmap: every rate has its count, and the headline matches it', () => {
  for (const t of [...M.trades, ...M.counties, M.base]) assert.equal(t.per100, Math.round(1000 * t.doors / (t.staffed + t.solo)) / 10);
  assert.equal(M.trades.reduce((s, t) => s + t.doors, 0), M.base.doors); assert.equal(M.counties.reduce((s, t) => s + t.doors, 0), M.base.doors);
  const top = [...M.trades].sort((a, b) => b.per100 - a.per100)[0];
  assert.ok(M.headline.startsWith(top.name) && M.headline.includes(Math.round(top.per100) + ' of every 100') && M.headline.includes(Math.round(M.base.per100) + ' of 100'));
});
ok('localmap: the second look is in the file, and its sites are off the map', () => {
  const f = J('tools/hubs/fixtures/localmap_found.json'), c = M.check; assert.equal(c.found, f.found.length); assert.ok(c.found < c.looked && c.hit100 === Math.round(100 * f.control.found / f.control.known));
  const seen = c.found / c.looked, hit = f.control.found / f.control.known; assert.equal(c.still100, Math.round(100 * (seen / hit - seen) / (1 - seen)));
  assert.equal(c.down_still + f.back_up.length, c.down_looked); assert.ok(M.down <= c.down_still && !/https?:|\.com/.test(JSON.stringify(f)));
});
ok('localmap: best areas never overlap and come best first', () => {
  for (const l of ['all', 'down', ...M.trades.map((t) => t.id)]) {
    const b = L.best(M, l, 5); assert.equal(b.length, 5);
    b.forEach((a, i) => { assert.ok(a.town && a.n > 0); if (i) assert.ok(a.n <= b[i - 1].n); for (const o of b.slice(0, i)) assert.ok(Math.abs(o.c[0] - a.c[0]) > 2 || Math.abs(o.c[1] - a.c[1]) > 2); });
    assert.ok(L.say(M, l).length > 40);
  }
});
ok('closemath: prices are the price book, never a copy that drifted', () => {
  const pb = J('agency/pricebook.json');
  for (const p of pb.packages) { const q = K.plans.find((x) => x.id === p.id); assert.equal(q.setup, p.setup); assert.equal(q.monthly, p.monthly); }
  assert.equal(K.plans.find((p) => p.id === 'noupfront').monthly, pb.no_upfront.monthly); assert.equal(K.commission, pb.commission.sale); assert.equal(K.pool, M.n);
});
ok('closemath: the year adds up by hand, and backwards equals forwards', () => {
  const y = C.year({ setup: 1500, monthly: 79 }, 2); assert.equal(y[0].total, 3158); assert.equal(y[11].total, 3000 + 24 * 79); assert.equal(C.year({ setup: 1500, monthly: 79 }, 2, 0, 300)[0].total, 2558);
  assert.ok(Math.abs(C.year({ setup: 0, monthly: 100 }, 1, 50)[1].repeat - 150) < 1e-9);
  for (const p of K.plans) {
    assert.ok(Math.abs(C.needNew(p, K.goal) - p.new_per_month) < 0.001, p.id); assert.equal(Math.ceil(12 * C.needNew(p, K.goal) - 1e-9), p.clients_year);
    const yes = C.needYes(p, 5000, 100, 8, 3, 300); assert.ok(Math.abs(C.year(p, C.perMonth(100, 8, yes), 3, 300)[11].total - 5000) < 1e-6); assert.ok(Math.abs(C.needCalls(p, 5000, 8, yes, 3, 300) - 100) < 1e-6);
  }
});
ok('closemath: luck (Poisson range, empty months, calls for one yes)', () => {
  assert.deepEqual(C.range80(24.5), [18, 31]); assert.deepEqual(C.range80(0.05), [0, 0]); assert.ok(Math.abs(C.none(2) - 0.1353) < 1e-4);
  const w = C.wilson(2, 40); assert.ok(Math.abs(w[0] - 1.38) < 0.05 && Math.abs(w[1] - 16.5) < 0.1);
  const k = C.callsForOne(8, 5); assert.ok(1 - Math.pow(1 - 0.004, k) >= 0.95 && 1 - Math.pow(1 - 0.004, k - 1) < 0.95);
});
ok('both pages: no close rate is claimed, the guess is called a guess, the files they load exist', () => {
  assert.ok(!('close' in K.published) && !/close rate|yes_rate/i.test(JSON.stringify(K))); assert.ok(/yes: null/.test(rd('tools/web_public/renaissance/hubs/s_closemath.js')));
  for (const id of ['localmap', 'closemath']) {
    const dir = path.join(WEB, 'renaissance/hubs'), h = fs.readFileSync(path.join(dir, id + '.html'), 'utf8');
    for (const m of h.matchAll(/(?:href|src)="([^"#]+)"/g)) assert.ok(fs.existsSync(path.join(dir, m[1].split('?')[0])), id + ': ' + m[1]);
    assert.ok(h.includes('data-theme-slot') && fs.existsSync(path.join(dir, 'poster-' + id + '.jpg')), id + ' poster');
  }
});
console.log(n + ' checks passed');
