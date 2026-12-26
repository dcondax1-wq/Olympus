import fs from 'node:fs'; import assert from 'node:assert';
const W = new URL('../tools/web_public/deepfield/', import.meta.url);
const { run } = await import(new URL('core/exp.js', W));
const G = JSON.parse(fs.readFileSync(new URL('data/golden_exp_browser.json', W)));
const near = (a, b, at) => {
  if (typeof b === 'number' && typeof a === 'number') return assert.ok(Math.abs(a - b) <= 2e-6, `${at}: ${a} vs ${b}`);
  if (b && typeof b === 'object') { assert.deepEqual(Object.keys(a).sort(), Object.keys(b).sort(), at); for (const k in b) near(a[k], b[k], at + '.' + k); return; }
  assert.equal(a, b, at);
};
const PART = process.env.PART || 'all', on = (p) => PART === 'all' || PART === p;
if (on('gold')) for (const c of G.cases) { near(run(G.table, c.spec), c.result, c.spec.id); console.log('ok', c.spec.id, c.result.verdict, c.result.n, c.result.p, c.result.pShift, c.result.pBy); }

// the research engine's own pinned cases (its lane writes them): same numbers here; its verdict and p use fewer tests of luck, so those get room
const G2 = new URL('data/golden_exp.json', W);
if (on('gold') && fs.existsSync(G2)) { const E = JSON.parse(fs.readFileSync(G2)); for (const c of E.cases) { const r = run(E.table, c.spec), w = c.result; for (const k of ['n', 'val', 'diff']) if (w[k] != null) assert.ok(Math.abs(r[k] - w[k]) <= 1e-3, `engine ${k}: ${r[k]} vs ${w[k]}`); assert.ok(Math.abs(r.base.val - w.base.val) <= 1e-3); if (w.ci && r.ci) w.ci.forEach((v, i) => assert.ok(Math.abs(r.ci[i] - v) <= 1e-3, `engine ci ${r.ci} vs ${w.ci}`)); if (w.p != null && r.p != null) assert.ok(Math.abs(r.p - w.p) <= 0.02, `engine p ${r.p} vs ${w.p}`); if (w.years) assert.equal(r.years.length, w.years.length); console.log('ok engine case', w.verdict, r.verdict); } }

// ---- the question bank: 60 questions, what each must turn into (written before the first run; score printed as it is)
const A = await import(new URL('core/analyst.js', W)), I = await import(new URL('core/import.js', W)), { createLoop } = await import(new URL('core/loop.js', W)), { memory } = await import(new URL('core/mem.js', W)), { hash } = await import(new URL('core/exp.js', W));
const J = (f) => JSON.parse(fs.readFileSync(new URL('data/' + f, W)));
if (!fs.existsSync(new URL('data/sessions.json', W))) { console.log('no session table on this branch: bank skipped'); process.exit(0); }
const T = A.prepare(J('sessions.json'), J('features.json')), any = (w, g) => [].concat(w).includes(g);
function score(file) {
  const bank = JSON.parse(fs.readFileSync(new URL(file, import.meta.url))), miss = []; let ok = 0;
  for (const b of bank) {
    const p = A.parse(b.q, T), s = p.spec || {}, o = (s.outcome || p.outcome || {}).f, f = (s.where || []).map((c) => c.f), why = [];
    if (p.kind !== b.kind) why.push(`kind ${p.kind}`); if (b.out && !any(b.out, o)) why.push(`outcome ${o}`); if (b.where && !b.where.every((x) => f.includes(x))) why.push(`where ${f}`); if (b.kind === 'exp' && !b.where && f.length) why.push(`extra ${f}`); if (b.by && s.by !== b.by) why.push(`by ${s.by}`); if (b.from && s.from !== b.from) why.push(`from ${s.from}`);
    if (why.length) miss.push(`${b.q} -> ${why.join(', ')}`); else ok++;
  }
  console.log(`${file}: ${ok}/${bank.length}`); miss.forEach((m) => console.log('  miss', m)); return [ok, bank];
}
const [n1, b1] = score('./a_analyst_bank.json'), [n2, b2] = score('./a_analyst_bank2.json');
assert.ok(n1 >= 58, 'question bank fell'); assert.ok(n2 >= +(process.env.BANK2_MIN || 0), 'second bank fell');

// ---- every question gets a full answer: a title, marked lines, no NaN / undefined, and no condition that was not known yet
const D = {}; for (const f of ['journal', 'experiments', 'strategies', 'skeptic', 'unknown', 'regimes', 'briefing', 'queue', 'inbox', 'status']) { const u = new URL(`data/${f}.json`, W); D[f] = fs.existsSync(u) ? JSON.parse(fs.readFileSync(u)) : null; }
const KINDS = ['fact', 'estimate', 'idea', 'unknown'], step = +(process.env.BANK_STEP || 1);
for (const data of [{}, D].filter((_, i) => PART !== 'answers' + (2 - i))) for (const b of b1.concat(b2).filter((_, i) => (on('answers1') || on('answers2')) && i % step === 0)) {
  const r = A.answer(b.q, { T, seed: 3, data }), all = JSON.stringify([r.title, r.lines, r.follow.map((f) => f.q), r.table && r.table.rows]);
  assert.ok(r.title && r.lines.length, b.q); assert.ok(r.lines.every((l) => KINDS.includes(l.k) && l.t), b.q); assert.ok(!/NaN|undefined|\[object|Infinity/.test(all), b.q + ' ' + all.slice(0, 400));
  if (r.kind === 'exp' && A.leaks(T, r.spec).length) assert.ok(r.lines.some((l) => /not a signal/.test(l.t)), 'look-ahead not said: ' + b.q);
}
// ---- the inbox's ideas run as their own test; the AI's words only ever become a checked test, and the question fits its limit
if (on('gold')) {
  for (const x of (D.inbox && D.inbox.items) || []) { const r = A.answer(x.idea.text, { T, data: D }); if (x.idea.spec) assert.equal(hash(r.spec), hash(x.idea.spec), x.idea.text); else assert.ok(r.kind === 'needs' && r.needs, x.idea.text); }
  const { aiSpec } = await import(new URL('core/ai.js', W)); let seen = ''; const fake = (text) => ({ ask: async (p) => { seen = p; return { ok: true, text }; } });
  const s = await aiSpec('is a quiet night followed by a wide day', T, fake('Sure: {"where":[{"f":"on_rng_atr","op":"<","v":0.4}],"outcome":{"f":"rth_rng_atr","stat":"mean"}}')); assert.equal(s.where[0].f, 'on_rng_atr'); assert.ok(seen.length < 2000 && seen.includes('quiet night') && seen.trim().endsWith(T.cols[T.cols.length - 1]), `prompt ${seen.length}`);
  assert.equal(await aiSpec('x', T, fake('{"where":[{"f":"account","op":">","v":1}],"outcome":{"f":"up","stat":"mean"}}')), null); assert.equal(await aiSpec('x', T, fake('buy now')), null);
}
// ---- the loop: real tests, never the same twice, remembered, stops at its budget
if (on('loop')) {
  const mem = memory(), news = [], L = createLoop({ T, mem, post: (m) => news.push(m), budget: 25 }); let n = 0; while (await L.step()) n++;
  assert.equal(n, 25); const E = await mem.all('exps'); assert.equal(new Set(E.map((e) => e.hash)).size, E.length); assert.equal(E.length, 25); assert.ok(E.every((e) => (e.spec.to || '') === A.TEST_TO || e.spec.by === '_year')); assert.ok(E.every((e) => !A.leaks(T, e.spec).length)); assert.equal(news.filter((m) => m.type === 'done').length, 25);
  const L2 = createLoop({ T, mem, budget: 5 }); await L2.ready; assert.equal(L2.state().tries, 25); while (await L2.step()); assert.equal((await mem.all('exps')).length, 30);
  const r = await L2.ask('Which day of the week has the biggest range?', {}); assert.ok(r.hash && r.queued > 0); assert.equal((await mem.all('asks')).length, 1); assert.ok((await mem.all('queue')).length > 0);
  const e = E.find((x) => (x.spec.where || []).length); assert.deepEqual(run(T, e.spec, { draws: e.result.verdict === 'holds up' ? 20000 : 2000 }).val, e.result.val);
  L2.budget(7, true); assert.equal(L2.state().left, 7); await L2.step(); L2.budget(3); assert.equal(L2.state().left, 2); L2.budget(1); assert.equal(await L2.step(), null);
  await assert.rejects(L2.runSpec({ where: [{ f: 'nope', op: '>', v: 1 }], outcome: { f: 'up', stat: 'mean' } }));
}
assert.equal(hash({ where: [{ f: 'a', op: '>', v: 1 }, { f: 'b', op: '<', v: 2 }], outcome: { f: 'c', stat: 'mean' } }), hash({ id: 5, q: 'x', where: [{ f: 'b', op: '<', v: 2 }, { f: 'a', op: '>', v: 1 }], outcome: { f: 'c', stat: 'mean' } }));
assert.equal(A.vet(T, { where: [{ f: '__proto__', op: '>', v: 1 }], outcome: { f: 'up', stat: 'mean' } }), null); assert.ok(A.vet(T, { where: [{ f: 'vix_prev', op: '>', v: 20 }], outcome: { f: 'up', stat: 'prob', op: '==', v: 1 } }));
// ---- his CSV: 60 made-up sessions in three formats give the same rows; a file without bars says so
if (on('csv')) {
  const bars = []; let px = 20000, a = 5; const u = () => { a = (Math.imul(a, 1664525) + 1013904223) >>> 0; return a / 4294967296; };
  for (let d = Date.UTC(2027, 0, 4) / 1e3; d < Date.UTC(2027, 3, 1) / 1e3; d += 86400) { const w = new Date(d * 1e3).getUTCDay(); if (w === 0 || w === 6) continue; const off = d < Date.UTC(2027, 2, 14) / 1e3 ? 5 : 4; for (let m = -360; m < 1020; m += 5) { const o = px, c = +(o + (u() - 0.5) * 20).toFixed(2); bars.push([d + off * 3600 + m * 60, o, +(Math.max(o, c) + u() * 5).toFixed(2), +(Math.min(o, c) - u() * 5).toFixed(2), c, 100]); px = c; } }
  const ny = (t) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(t * 1e3)).map((x) => [x.type, x.value])); return p; };
  const f1 = 'time,open,high,low,close,volume\n' + bars.map((b) => b.join(',')).join('\n'), f2 = 'Date;Time;Open;High;Low;Close;Volume\n' + bars.map((b) => { const p = ny(b[0]); return `${p.month}/${p.day}/${p.year};${p.hour}:${p.minute};${b.slice(1).join(';')}`; }).join('\n'), f3 = bars.map((b) => new Date(b[0] * 1e3).toISOString() + ',' + b.slice(1).join(',')).join('\n');
  const R = [f1, f2, f3].map((f) => { const c = I.readCsv(f); assert.equal(c.bars.length, bars.length); assert.equal(c.step, 300); return I.toSessions(c.bars, c.step, T.cols).rows; });
  assert.ok(R[0].length > 40); assert.deepEqual(R[1], R[0]); assert.deepEqual(R[2], R[0]); assert.throws(() => I.readCsv('hello\nworld\nfoo')); const M = I.merge({ cols: T.cols, rows: T.rows }, R[0].map((row) => ({ date: row[0], cols: T.cols, row }))); assert.equal(M.rows.length, T.rows.length + R[0].length); assert.equal(M.own, R[0].length);
}
console.log('all fine');
