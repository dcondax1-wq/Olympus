// node tests/test_w26_a_ops.mjs : the thinking of agency/ops (lane a-ops, wave 12-26). No browser, no network.
import { readFileSync } from 'node:fs';
import * as O from '../tools/web_public/agency/ops/opscore.js';
const S = JSON.parse(readFileSync(new URL('../tools/web_public/agency/ops/services.json', import.meta.url))).services;
let n = 0, bad = 0; const ck = (t, ok, x) => { n++; if (!ok) { bad++; console.log('[FAIL] ' + t, x === undefined ? '' : JSON.stringify(x)); } };
const now = new Date(2026, 11, 26, 12), c = { id: 'a', name: 'Sample', pkg: 'starter', extras: [], start: '2026-12-22', done: {} };
let st = O.status(S, c, now);
ck('starts with the proposal', st.next.key === 'proposal.0' && !st.live);
ck('time left = the package', st.left === O.worth(S, 'starter').first, st.left);
ck('an extra adds its work', O.status(S, { ...c, extras: ['ads'] }, now).left === st.left + S.find(s => s.id === 'ads').first);
ck('every service ends with a gate', O.mine(S, c).every(s => O.launch(S, c).some(t => t.key === s.id + '.gate' && t.lines.length > 3)));
let guard = 0; while (!O.status(S, c, now).live && guard++ < 200) c.done[O.status(S, c, now).next.key] = 1;
st = O.status(S, c, now);
ck('all launch work done = live, then the month', st.live && st.next && /@2026-12/.test(st.next.key), st.next && st.next.key);
ck('a month in full = the estimate', O.status(S, { ...c, extras: S.filter(s => !s.in.includes('starter')).map(s => s.id) , done: Object.fromEntries(O.launch(S, { ...c, extras: S.map(s => s.id) }).map(t => [t.key, 1])) }, now).left === S.reduce((a, s) => a + s.monthly, 0));
ck('week tasks wait for their week', O.monthly(S, { ...c, extras: ['ads'] }, new Date(2026, 11, 3)).filter(t => t.svc.id === 'ads').length === 1 && O.monthly(S, { ...c, extras: ['ads'] }, now).filter(t => t.svc.id === 'ads').length === 4);
for (const t of O.monthly(S, c, now)) c.done[t.key] = 1;
ck('a finished month is finished', O.status(S, c, now).next === null && O.lights(S, c, now).every(x => x.part === 1));
ck('a new month starts clean', O.status(S, c, new Date(2027, 0, 1, 9)).next !== null);
ck('due date', O.due({ start: '2026-12-22' }, 7, now).left === 3 && O.due({ start: '2026-12-22' }, undefined, now) === null && O.due({ start: '2026-12-10' }, 7, now).left === -9);
const d = { id: 'b', name: 'B', pkg: 'callengine', start: '2026-12-25', done: {} }, e = { ...d, id: 'e', start: '2026-12-20' };
ck('the oldest open launch comes first', O.first(S, [c, d, e], now).id === 'e' && O.first(S, [], now) === null);
ck('reads an intake file and deliver.json', O.fromFile('{"name":"X","package":"growth"}', now).pkg === 'callengine' && O.fromFile('{"client":"Y","package":"starter"}', now).name === 'Y');
for (const t of ['nope', '{}', '[]']) { let m = ''; try { O.fromFile(t, now); } catch (x) { m = x.message; } ck('a wrong file says so', /not an intake|no business name/.test(m), m); }
ck('minutes in words', O.hm(45) === '45 min' && O.hm(60) === '1 h' && O.hm(225) === '3 h 45 min');
console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
