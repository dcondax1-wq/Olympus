// Lane p-habits (wave 12-26): the habits module's pure part, in node: node tests/test_w26_p_habits.mjs
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public', 'renaissance'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'w26-habits-'));
const load = async (f) => { const d = path.join(tmp, path.basename(f, '.js') + '.mjs'); fs.copyFileSync(path.join(root, f), d); return import(pathToFileURL(d).href); };
const K = await load('plx/habits-core.js'), C = await load('plancore.js');
let ok = 0, bad = 0; const T = (n, v, info) => { if (v) ok++; else { bad++; } console.log((v ? '[PASS] ' : '[FAIL] ') + n + (v ? '' : '  -> ' + JSON.stringify(info))); };
const today = '2026-12-28', H = (id, x) => C.normHabit({ id, name: id, created: '2026-10-01', ...x });

// runs: the same number as the planner's own rule, on 400 random logs
let same = 0, seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, diff = [];
for (let i = 0; i < 400; i++) { const h = H('a', { per: i % 4 ? 'day' : 'week', target: 1 + (i % 5), created: K.addDays(today, -Math.floor(rnd() * 90)) }), L = {}, q = rnd(); for (let k = 0; k < 95; k++) if (rnd() < q) L[K.addDays(today, -k)] = { a: 1 };
  const a = K.runs(h, L, today).now, b = C.habitStats(h, L, today).streak; if (a === b) same++; else diff.push([i, h, a, b]); }
T('runs: 400 random logs give the same run as plancore habitStats', same === 400, diff.slice(0, 2));
const L1 = {}; for (const d of [1, 2, 4, 5, 8, 9, 10]) L1['2026-12-' + String(d).padStart(2, '0')] = { a: 1 };
T('runs: one miss is forgiven, two in a row end it; the longest is kept', K.runs(H('a', { created: '2026-12-01' }), L1, '2026-12-10').now === 3 && K.runs(H('a', { created: '2026-12-01' }), L1, '2026-12-10').best === 4, K.runs(H('a', { created: '2026-12-01' }), L1, '2026-12-10'));
T('runs: today not ticked yet never breaks a run', K.runs(H('a', { created: '2026-12-01' }), L1, '2026-12-11').now === 3);

// the store
const S = K.normStore({ routines: [{ id: 'm', name: 'Morning', from: '06:00', to: '09:00', steps: [{ h: 'a', m: 5 }, { h: 'b', m: 10 }, { h: 'a' }] }, { id: 'm', name: 'Evening', from: '22:00', to: '01:00', days: 'weekdays', steps: ['b', 'c'] }, { name: '' }, 5], checks: { '2026-12-28': { sleep: 7.3, energy: 4 }, 'x': { sleep: 1 }, '2026-02-31': { sleep: 7 }, '2026-12-27': { sleep: 40, energy: 9 } } });
T('store: one habit sits in one routine, bad rows and bad days are dropped, ids stay unique', S.routines.length === 2 && S.routines[0].steps.length === 2 && S.routines[1].steps.length === 1 && S.routines[1].id !== 'm' && Object.keys(S.checks).join() === '2026-12-28' && S.checks['2026-12-28'].sleep === 7.5, S);
T('store: garbage reads as empty', [null, 5, [], 'x', { routines: 3, checks: [] }].every((x) => { const s = K.normStore(x); return !s.routines.length && !Object.keys(s.checks).length; }));
T('store: sleep 0 is a real answer, a missing one is not', K.normCheck({ sleep: 0 }).sleep === 0 && K.normCheck({ sleep: null, energy: 3 }).sleep === undefined);
const S2 = K.assign(S, 'a', S.routines[1].id); T('assign: the habit moves and keeps its minutes; the source store is untouched', !S2.routines[0].steps.some((x) => x.h === 'a') && S2.routines[1].steps.find((x) => x.h === 'a').m === 5 && S.routines[0].steps.length === 2);
T('move: order changes, past a deleted habit too, never off the end', K.moveStep(S, 'm', 'b', -1).routines[0].steps[0].h === 'b' && K.moveStep(S, 'm', 'a', -1).routines[0].steps[0].h === 'a'
  && K.moveStep({ routines: [{ id: 'q', name: 'Q', steps: ['a', 'gone', 'b'] }] }, 'q', 'a', 1, new Set(['a', 'b'])).routines[0].steps.map((x) => x.h).join() === 'gone,b,a');
T('window: a routine may pass midnight', K.inWindow(S.routines[1], 23 * 60) && K.inWindow(S.routines[1], 30) && !K.inWindow(S.routines[1], 60) && !K.inWindow(S.routines[0], 540));

// the line on Today
const hs = [H('a'), H('b'), H('c'), H('w', { per: 'week', target: 2 })];
T('line: no habits, no line', K.slotLine([], {}, S, today, 420) === null && K.slotLine([{ ...hs[0], archived: true }], {}, S, today, 420) === null);
let l = K.slotLine(hs, {}, S, today, 420); T('line: the routine of the hour, its next step and minutes', l.kind === 'routine' && l.next.h.id === 'a' && l.n === 2 && l.left === 15, l);
l = K.slotLine(hs, { [today]: { a: 1, b: 1 } }, S, today, 420); T('line: a finished routine gives way to the dots', l.kind === 'dots' && l.done === 2 && l.n === 3 && l.items.length === 4, l);
l = K.slotLine(hs, { [today]: { a: 1 } }, S, today, 720); T('line: outside every routine, the dots', l.kind === 'dots', l);
l = K.slotLine(hs, { '2026-12-29': { w: 1 }, '2026-12-28': { w: 1 } }, S, '2026-12-30', 720); T('line: a weekly habit at its number leaves', !l.items.some((x) => x.h.id === 'w'), l);
T('groups: every live habit appears exactly once, on weekdays and weekends', ['2026-12-28', '2026-12-27'].every((d) => K.groups(hs, {}, S, d, 0).flatMap((g) => g.steps).map((x) => x.h.id).sort().join() === 'a,b,c,w'));

T('due: a weekly habit asks for a day only when the days left are just enough', !K.due(hs[3], {}, '2026-12-28') && !K.due(hs[3], {}, '2027-01-01') && K.due(hs[3], {}, '2027-01-02') && K.due(hs[3], { '2026-12-28': { w: 1 } }, '2027-01-03') && !K.due(hs[3], { '2026-12-28': { w: 1 }, '2026-12-29': { w: 1 } }, '2027-01-03'));

// heat
const ht = K.heat(hs, { [today]: { a: 1, w: 1 }, '2026-09-30': { a: 1 } }, today, 14, '');
T('heat: Monday first, ends in this week, days to come are blank, before the start is blank', ht.length === 14 && ht[13][0].d === today && ht[13][1].later && ht[13][0].n === 4 && ht[13][0].done === 2 && ht[0].every((x) => x.d < '2026-10-01' ? x.p == null || x.done : true), ht[13]);
T('heat: levels', [null, 0, 0.2, 0.5, 0.9, 1].map(K.level).join() === '-1,0,1,2,3,4');

// what goes together
const mk = (gap, n) => { const log = {}, ch = {}; for (let k = 1; k <= n; k++) { const d = K.addDays(today, -k), on = k % 2; if (on) log[d] = { a: 1 }; ch[d] = { energy: Math.min(5, Math.max(1, 3 + (on ? gap : 0) + (Math.floor(k / 2) % 2 ? 1 : 0))), sleep: 7 }; } return K.together([H('a')], log, ch, {}, today); };
let g = mk(1, 60), e = g.ready.find((r) => r.id === 'a-energy'); T('together: a real gap is found with both counts', e && e.nYes === 30 && e.nNo === 30 && Math.abs(e.diff - 1) < 0.1 && e.clear, e);
g = mk(0, 60); e = g.ready.find((r) => r.id === 'a-energy'); T('together: no gap is never called clear', e && !e.clear && e.p > 0.5, e);
g = mk(1, 19); T('together: under the fixed minimum nothing is compared', !g.ready.length && g.waiting.find((r) => r.id === 'a-energy').label1 && g.waiting.find((r) => r.id === 'a-energy').diff === undefined, g.ready);
{ const log = { [today]: { a: 1 } }, ch = { [today]: { energy: 5, sleep: 8 } }; const w = K.together([H('a')], log, ch, {}, today).waiting; T('together: today is not over, so it never counts', w.every((r) => r.nYes + r.nNo === 0), w); }
{ const log = {}, ch = {}; for (let k = 1; k <= 40; k++) { const d = K.addDays(today, -k); if (k % 2) log[d] = { a: 1 }; ch[K.addDays(d, 1)] = { sleep: k % 2 ? 8 : 6 }; } const r = K.together([H('a')], log, ch, {}, today).ready.find((x) => x.id === 'a-sleep'); T('together: sleep is the night after the habit', r && Math.abs(r.yes - 8) < 1e-9 && Math.abs(r.no - 6) < 1e-9, r); }
{ let luck = 0, tot = 0; for (let i = 0; i < 60; i++) { const log = {}, ch = {}; for (let k = 1; k <= 60; k++) { const d = K.addDays(today, -k); log[d] = {}; for (const x of ['a', 'b', 'c']) if (rnd() < 0.5) log[d][x] = 1; ch[d] = { energy: 1 + Math.floor(rnd() * 5), sleep: 5 + Math.floor(rnd() * 8) / 2 }; } const q = K.together([H('a'), H('b'), H('c')], log, ch, {}, today); tot++; if (q.ready.some((r) => r.clear)) luck++; }
  T(`together: pure noise is called clear in at most 1 of 10 phones (${luck} of ${tot})`, luck / tot <= 0.1, luck); }
{ const log = {}, dc = {}; for (let k = 1; k <= 60; k++) { const d = K.addDays(today, -k); if (k % 2) log[d] = { a: 1 }; if (k < 9) dc[d] = 2; } const few = K.together([H('a')], log, {}, dc, today).ready.some((r) => r.what === 'tasks'); for (let k = 9; k <= 40; k++) dc[K.addDays(today, -k)] = 1; T('together: finished tasks are compared only once 10 days have one', !few && K.together([H('a')], log, {}, dc, today).ready.some((r) => r.id === 'a-tasks')); }
{ const hs12 = Array.from({ length: 12 }, (_, i) => H('k' + i, { created: '2026-01-01' })), log = {}, ch = {}, dc = {}; for (let k = 1; k <= 200; k++) { const d = K.addDays(today, -k); log[d] = {}; for (const x of hs12) if (rnd() < 0.6) log[d][x.id] = 1; ch[d] = { energy: 1 + (k % 5), sleep: 6 + (k % 4) }; dc[d] = k % 4; } const t0 = performance.now(), q = K.together(hs12, log, ch, dc, today), ms = performance.now() - t0; T(`together: ${q.asked} questions over ${K.LOOK_BACK} days take ${Math.round(ms)} ms`, q.asked === 38 && ms < 1500, ms); }
T('weekdays: silent until each weekday came round 6 times, and when all are alike', K.weekdays(H('a', { created: '2026-12-01' }), {}, today) === null && K.weekdays(H('a'), {}, today) === null);
{ const log = {}; for (let d = '2026-10-01'; d < today; d = K.addDays(d, 1)) if (K.dow(d) !== 0) log[d] = { a: 1 }; const w = K.weekdays(H('a'), log, today); T('weekdays: Sunday slips', w && w.worst.w === 0 && w.worst.k === 0 && w.worst.n >= 6, w); }
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
