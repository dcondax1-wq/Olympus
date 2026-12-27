// JARVIS never shows a number from a list that was not checked against the Do Not Call registry in the last 31 days.
//   node tests/test_w26_j-dnc.mjs
import fs from 'node:fs';
import { createBizPack } from '../tools/web_public/jarvis/bizpack/index.js';
import { dialable } from '../tools/web_public/jarvis/bizpack/leads.js';
const read = (p) => JSON.parse(fs.readFileSync(new URL('../tools/web_public/' + p, import.meta.url), 'utf8')), F = read('jarvis/bizpack/calllist.json'), P = read('agency/portal/calllist.json'), NOW = Date.parse('2026-12-28T15:00:00Z');
let n = 0, bad = 0; const ok = (t, c, x) => { n++; if (!c) { bad++; console.log('FAIL', t, x || ''); } };
const ten = (s) => String(s || '').replace(/\D/g, '').slice(-10), ids = new Set(P.leads.map((x) => ten(x.phone)));
if (P.dnc !== 'scrubbed') ok('the caller list is not checked, so the file holds no number', F.dnc === 'unchecked' && F.leads.every((x) => !x.phone) && !/\(\d{3}\) \d{3}-\d{4}/.test(JSON.stringify(F)));
else ok('every number is still on the caller list', F.leads.every((x) => ids.has(ten(x.phone))));
const NUM = '(301) 555-0100', make = (head) => ({ ...F, ...head, leads: F.leads.map((x, i) => ({ ...x, phone: i ? '(301) 555-0199' : NUM })) }), store = { getItem: () => null, setItem() {} };
const pack = (file) => createBizPack({ storage: store, now: () => NOW, getJSON: async (p) => (/bizpack\/calllist/.test(p) ? file : read(String(p).replace(/^.*?(agency|jarvis)\//, '$1/')))});
const all = async (file) => { const p = pack(file), out = []; for (const q of ['who should i call first', 'tell me about the first one']) { const r = await p.ask(q, {}); out.push(r); } out.push(await p.named('call ' + F.leads[0].name)); return out; };
for (const [name, head, want] of [['not checked', { dnc: 'unchecked', dnc_date: '' }, false], ['no word about it', { dnc: undefined, dnc_date: undefined }, false], ['STALE', { dnc: 'STALE', dnc_date: '2026-12-20' }, false], ['checked 40 days ago', { dnc: 'scrubbed', dnc_date: '2026-11-18' }, false], ['checked last week', { dnc: 'scrubbed', dnc_date: '2026-12-21' }, true]]) {
  const f = make(head), rs = await all(f); ok(`${name}: may he dial`, dialable(f, NOW) === want);
  for (const r of rs) { const s = JSON.stringify(r); ok(`${name}: ${want ? 'a number' : 'no number and no Call button'}`, r && r.text && (want ? /555-01/.test(s) : !/555-01|tel:/.test(s) && /Do Not Call/.test(r.text)), s.slice(0, 260)); }
  ok(`${name}: the Call button`, (rs[2].apps.length === 1) === want);
}
console.log(`${n - bad} of ${n} passed`); process.exit(bad ? 1 : 0);
