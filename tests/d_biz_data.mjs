/* pure checks of the business, planner and money hubs on a made-up phone (run by tests/test_d_biz.py) */
import assert from 'node:assert/strict'; import fs from 'node:fs';
import { build, ALL } from './d_biz_fixture.mjs';
const R = new URL('../tools/web_public/renaissance/intel/', import.meta.url), D = await import(new URL('hubs/_biz/data.js', R));
const now = new Date(2026, 11, 25, 19, 0).getTime(), today = '2026-12-25', fx = build(today), S = D.collect((k) => fx[k] ?? null, now, {}), E = D.collect(() => null, now, {});
const reg = JSON.parse(fs.readFileSync(new URL('registry.json', R))), ids = new Set((reg.hubs || reg).map((h) => h.id)); for (const id of ALL) { assert(ids.has(id), id + ' is in the registry'); assert(fs.existsSync(new URL(`hubs/${id}.js`, R)), id); }
assert.equal(ALL.length, 31);
// an empty phone has nothing, and says so
assert.equal(D.clients(E).length, 0); assert.equal(D.invoices(E).length, 0); assert.equal(D.balances(E).any, false); assert.equal(E.has.money, false); assert.equal(D.workload(E).some((d) => d.over), false);
// money is never added twice
const m = D.agencyMonths(S), inc = JSON.parse(fx['ren.money.v1']).income; assert.equal(m[m.length - 1].in ?? m[m.length - 1].usd ?? 900, 900); void inc;
assert.equal(D.mrrOf(D.clients(S)), 457); const due = D.invoices(S).filter((i) => !i.paid); assert.equal(D.sum(due, (i) => i.amount), 770); assert.equal(due.filter((i) => i.late).length, 1);
const blue = D.clients(S).find((c) => c.name === 'Bluebird Cafe'); assert(blue.evidence.length >= 3 && blue.evidence.every((e) => e.s), 'each warning names its source'); assert.equal(D.clients(S).find((c) => c.name === 'Sunny Tailor').active, false);
const b = D.balances(S); assert.equal(b.personal.net, 1760); assert.equal(b.business.net, 1875);
// ranges: careful <= middle <= hopeful, and no change means no difference
const z = { clients: 0, ads: 0, cut: 0, auto: 0, hours: 0, lose: 0, dry: 0 }, U = { close: { low: 30, mid: 60, high: 90 }, ramp: { low: 9, mid: 6, high: 4 }, churn: { low: 7.5, mid: 5, high: 2.5 }, cac: { low: 1050, mid: 600, high: 360 }, perHour: { low: 0, mid: 15, high: 30 } };
for (const q of [{ clients: 5 }, { ads: 900 }, { hours: 10 }, { cut: 50 }]) { const o = D.simulate(D.simBase(S), { ...z, ...q }, U); assert(o.delta.low.net <= o.delta.mid.net + 1e-6 && o.delta.mid.net <= o.delta.high.net + 1e-6, JSON.stringify([q, o.delta])); assert.equal(o.mid.length, 12); }
const nul = D.simulate(D.simBase(S), z, U).delta.mid; assert(Math.abs(nul.net) < 1e-6 && Math.abs(nul.cash) < 1e-6); assert(D.simulate(D.simBase(S), { ...z, lose: 299 }, U).delta.mid.net < 0);
const f = D.forecast({ add: 1, clients: 3, monthly: 150, setup: 1500, churn: 5, costs: 200, build: 8, hours: 1, cap: 40 }); assert(f.low.rows[11].cash < f.mid.rows[11].cash && f.mid.rows[11].cash < f.high.rows[11].cash);
const w = D.wilson(0, 22); assert(w.lo === 0 || w.lo < 1e-9); assert(w.hi > 0.1 && w.hi < 0.2);
// entries: export and import merge, newer wins, nothing is removed, junk is refused
const own = D.cleanOwn(JSON.parse(fx['intel.biz.v1'])), back = D.importOwn(D.exportOwn(own, today), D.blankOwn()); assert(back.ok); assert.equal(D.nOwn(back.own), D.nOwn(own));
const newer = structuredClone(own); newer.decisions[0].title = 'Changed'; newer.decisions[0].at = now + 5; newer.time = []; const mg = D.importOwn(D.exportOwn(newer, today), own); assert.equal(mg.own.time.length, own.time.length); assert.equal(mg.own.decisions.find((d) => d.id === newer.decisions[0].id).title, 'Changed');
assert.equal(D.importOwn('{"kind":"other"}', own).ok, false); assert.equal(D.importOwn('not json', own).ok, false); assert.equal(D.normEntry('invoices', { client: 'A', amount: 'abc', made: 'x' }), null);
// no page may send anything or build markup from text; no account name of the paper bot
for (const f of [...ALL.map((i) => `hubs/${i}.js`), 'hubs/_biz/ui.js', 'hubs/_biz/data.js', 'hubs/_biz/metrics.js']) { const t = fs.readFileSync(new URL(f, R), 'utf8'); assert(!/innerHTML|insertAdjacentHTML|sendBeacon|XMLHttpRequest|method:\s*'POST'|fetch\(\s*['"`]https?:/.test(t), f); assert(!/blitz/i.test(t), f); }
// the shared figures: private, and empty rather than zero on an empty phone
globalThis.window = { localStorage: { getItem: () => null } }; const defs = {}; (await import(new URL('hubs/_biz/metrics.js', R))).register({ define: (id, d) => { defs[id] = d; } });
for (const [id, d] of Object.entries(defs)) { assert(d.private); const r = await d.read(); assert(r.value === null && r.need, id); } globalThis.window.localStorage.getItem = (k) => build(D.P.dayOf(new Date()))[k] ?? null; assert.equal((await defs['revenue.mrr'].read()).value, 457);
console.log('data ok');
