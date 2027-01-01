// WHICH APP HE MEANS: node tests/test_p0101_phone_read.mjs [said|held] [--misses]     sentences: tests/p0101_phone/*.json, written by somebody who had not seen the reader
import fs from 'node:fs'; import { createReader } from '../tools/web_public/jarvis/apps60/parse.js'; import { APPS } from '../tools/web_public/jarvis/apps60/list.js';
const A = process.argv.slice(2), miss = A.includes('--misses'), which = A.filter((x) => !x.startsWith('-')), R = createReader(APPS), arr = (x) => (Array.isArray(x) ? x : [x]); let bad = 0;
const word = (s) => String(s || '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9@_ ]+/g, ' ').replace(/^(?:the|my|a|an|some|our) /, '').replace(/\s+/g, ' ').trim();
/** right = nothing wrong; half = the right app, other words or another door in it; wrong = it opens something he did not ask for, or nothing */
export function mark(x, r) {
  const apps = arr(x.app); if (!r) return apps.includes(null) ? 'right' : 'deaf'; if (!apps.some((a) => a && (a === r.app || (a.endsWith('*') && (a.slice(0, -1) === r.star || (r.star && a.slice(0, -1) === r.star)))))) return apps.every((a) => a === null) ? 'jumped' : 'wrong';
  const act = arr(x.act).includes(r.act) || (/^(?:search|play|near|profile)$/.test(r.act) && arr(x.act).some((a) => /^(?:search|play|near|profile)$/.test(a))) || (r.act === 'route' && arr(x.act).includes('near')) || (r.act === 'near' && arr(x.act).includes('route')), q = x.q == null ? true : arr(x.q).some((q) => word(q) === word(r.q) || word(q) === word(r.place));
  const mode = !x.mode || arr(x.mode).includes(r.mode); return (act && q || r.act === 'open' && arr(x.act).includes('open')) && mode ? 'right' : 'half';
}
for (const f of which.length ? which : ['said', 'held']) {
  const L = JSON.parse(fs.readFileSync(new URL(`./p0101_phone/${f}.json`, import.meta.url), 'utf8')), n = {}; const rows = L.map((x) => { const r = R.read(x.say, {}), m = mark(x, r); n[m] = (n[m] || 0) + 1; return [m, x, r]; });
  if (miss) for (const [m, x, r] of rows) if (m !== 'right') console.log(`${m.padEnd(6)} "${x.say}"  want ${JSON.stringify({ app: x.app, act: x.act, q: x.q })}  got ${JSON.stringify(r)}`);
  const good = (n.right || 0) + (n.half || 0) / 2, jumps = (n.jumped || 0) + (n.wrong || 0); console.log(`${f}: ${L.length} sentences, right ${n.right || 0}, half ${n.half || 0}, not heard ${n.deaf || 0}, wrong app ${n.wrong || 0}, jumped without being asked ${n.jumped || 0} = ${(good / L.length * 100).toFixed(1)} percent`);
  const ok = good / L.length >= 0.9 && jumps / L.length <= 0.02; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${f}: nine in ten right, at most two in a hundred jump wrongly`); if (!ok) bad++;
}
process.exit(bad ? 1 : 0);
