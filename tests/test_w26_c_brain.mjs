// The shared candle reader against the recorded files. node tests/test_w26_c_brain.mjs
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), D = ROOT + '/research/design/chart-1226/shared/', req = createRequire(import.meta.url);
const H = JSON.parse(fs.readFileSync(D + 'history.json')), CR = req(D + 'reader.js').load(H); let bad = 0, n = 0;
const ok = (c, w) => { n++; if (!c) { bad++; console.log('FAIL', w); } }, W = (d, h, m) => Date.parse(`${d}T${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:00Z`) / 1000, X = '2026-12-23';
// 1. the known candles
const a = CR.at(X, W(X, 9, 45)), b = CR.at(X, W(X, 10, 20));
ok(a.clock === '9:40 AM' && a.o === 27802.5 && a.c === 27957.75 && Math.round(a.move) === 155, '9:40 prices'); ok(Math.round(a.range) === 180 || a.range === 180.5, '9:40 range'); ok(a.size.toFixed(1) === '2.0', '9:40 size ' + a.size);
ok(a.flow.d === 876 && a.kind === 'Breakout' && a.levels.some((l) => l.id === 'pdh' && l.px === 27862 && l.ev === 'broke'), '9:40 flow, kind, level');
ok(b.clock === '10:15 AM' && b.o === 27977.25 && b.c === 27856.25 && b.flow.d === 2117 && b.kind === 'Soaked up', '10:15');
ok(CR.at(X, W(X, 9, 44)).clock === '9:35 AM', 'a forming candle is never read');
// 2. every candle = data/NQ_5m.csv, flow = of_strip.json, usual size recomputed here
const rows = fs.readFileSync(ROOT + '/data/NQ_5m.csv', 'utf8').trim().split('\n').slice(1).map((r) => r.split(',').map(Number)), at = new Map(rows.map((r) => [r[0], r]));
const strip = JSON.parse(fs.readFileSync(ROOT + '/tools/web_public/nq/of_strip.json'));
for (const d of Object.keys(H.days)) { const c = CR.ctx(d); let miss = 0; for (const q of c.bars) { const r = at.get(q.t + 18000); if (!r || r[1] !== q.o || r[2] !== q.h || r[3] !== q.l || r[4] !== q.c) miss++; } ok(!miss, `${d}: ${miss} candles differ from the file`); }
if (strip.day === X) for (const s of strip.bars) { const [h, m] = s.t.split(':').map(Number), r = CR.near(X, W(X, h, m)); ok(r && r.flow.d === s.cells.reduce((q, c) => q + c[1] - c[2], 0), 'flow ' + s.t); }
const ny = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', hour: '2-digit', minute: '2-digit' }), lim = W(X, 0, 0) + 18000 - 21600;
for (const [h, m] of [[9, 40], [10, 15], [14, 0]]) { const want = `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`, v = []; for (let i = rows.length - 1; i >= 0 && v.length < 60; i--) if (rows[i][0] < lim && rows[i][0] % 3600 === m * 60 && ny.format(rows[i][0] * 1000) === want) v.push(rows[i][2] - rows[i][3]); v.sort((p, q) => p - q); ok(Math.abs((v[29] + v[30]) / 2 - CR.near(X, W(X, h, m)).med) < 0.002, 'usual size ' + want); }
// 3. only what was known then: cutting the day off after a candle changes nothing in its reading
for (const d of Object.keys(H.days)) { const c = CR.ctx(d), R = CR.day(d); let diff = 0; for (let i = 0; i < c.bars.length; i += 7) { const cut = { ...c, bars: c.bars.slice(0, i + 1), levels: c.levels.filter((l) => l.from <= c.bars[i].t) }; if (JSON.stringify(CR.read(cut, i)) !== JSON.stringify(R[i])) diff++; } ok(!diff, `${d}: ${diff} readings used the future`);
  for (const r of R) { ok(CR.KINDS.includes(r.kind) && r.text.length <= 110 && r.short.length <= 44 && !/(up|down|by|within) 0\b/.test(r.text) && !/undefined|NaN|null|will |should /.test(r.text), d + ' ' + r.clock + ': ' + r.text); if (!r.flow) ok(!/Buyers|Sellers/.test(r.text), 'flow words without flow'); } }
// 4. history: counts add up, base beside every number, paths agree with the past flag
const all = CR.touchOdds(), P = CR.paths(); ok(all.n === P.length && all.past + all.back === all.n && all.base.n > 50000, 'touch counts'); ok(H.touch.ids.reduce((s, id) => s + CR.touchOdds({ id }).n, 0) === all.n, 'by level');
ok(P.every((p) => { const v = p.path(); return v.length === H.touch.width && (Math.abs(v[v.length - 1]) <= p.u || (v[v.length - 1] > 0) === p.past); }), 'paths end where the flag says');
{ const S = CR.ctx(X), d23 = P.filter((p) => p.date === X); ok(d23.length > 3, 'Dec 23 touches'); for (const p of d23) { const l = S.levels.find((q) => q.id === p.id), i = S.bars.findIndex((q) => q.t === S.t0 + p.slot * 300), z = S.bars[i + 12]; ok(p.side > 0 ? S.bars[i].h >= l.px : S.bars[i].l <= l.px, 'touch ' + p.id); ok(((z.c - l.px) * p.side > 0) === p.past, 'hour later ' + p.id); } }
for (const part of ['day', 'night']) for (const k of CR.KINDS) { const o = CR.kindOdds(k, part); ok(o && o.on <= o.n && o.basePct > 40 && (o.n >= 30 || /too few/.test(o.text)), 'odds ' + part + ' ' + k); }
ok(CR.atlas([], 1) === null, 'no plan'); const g = CR.atlas([{ state: 'waiting', kind: 'sr', code: 'sr.wait', side: 'long', px: 100, level: 'the London low' }], 110); ok(g.lit === 0 && g.gap === 10 && g.next === 'Get there', 'atlas step');
const A = (o) => CR.atlas([{ state: 'close', kind: 'sr', side: 'short', px: 100, entry: 99.75, level: 'the London high', when: 'No trade as it stands.', ...o }], 104);
ok(A({ code: 'sr.swept' }).lit === 2 && A({ code: 'sr.swept' }).gap === 4 && A({ code: 'signal' }).lit === 3 && A({ code: 'deep' }).refused && A({ code: 'on', state: 'on' }).lit === 4 && A({ code: 'macd.swept', kind: 'macd', entry: 98 }).gap === 6, 'atlas steps');
ok(CR.clues(a).some((c) => /876 more/.test(c.text)) && CR.clues(b).some((c) => c.k === 'soaked') && CR.day('2026-12-22').every((r) => CR.clues(r).every((c) => !/undefined|NaN/.test(c.text))), 'clues');
ok(Object.values(H.reach).every((g) => g.every((q, i) => q.n > 1000 && (!i || q.mid > g[i - 1].mid))) && CR.reachOdds(2.01).from === 2, 'reach');
ok(fs.readFileSync(D + 'history.js', 'utf8').includes(JSON.stringify(H.touch.rows).slice(0, 200)), 'history.js is the same data');
console.log(`${n - bad} of ${n} checks passed`); process.exit(bad ? 1 : 0);
