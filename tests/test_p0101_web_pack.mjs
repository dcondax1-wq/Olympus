// WEB 2027-01-01: the packs on the phone. Every line: three strings, plain words, short enough to say, one answer per wording.
//   node tests/test_p0101_web_pack.mjs [--list]
import assert from 'node:assert/strict'; import fs from 'node:fs';
import { createPacks, FILES } from '../tools/web_public/jarvis/web/pack.js';
const DIR = new URL('../tools/web_public/jarvis/web/pack/', import.meta.url), bad = [], seen = new Map(); let n = 0, lines = 0, forms = 0; const twice = []; const ok = (c, m) => { n++; if (!c) bad.push(m); };
for (const f of FILES) {
  if (!fs.existsSync(new URL(f + '.js', DIR))) { bad.push('missing pack ' + f); continue; }
  const src = fs.readFileSync(new URL(f + '.js', DIR), 'utf8'), L = (await import(new URL(f + '.js', DIR))).default; ok(Array.isArray(L) && L.length > 40, f + ' is short'); ok(!/<script|javascript:/i.test(src) && (f === 'tech' || !/https?:\/\//i.test(src)), f + ' holds a link');
  for (const e of L) {
    lines++; const where = `${f}: ${String(e && e[0]).slice(0, 50)}`; ok(Array.isArray(e) && e.length >= 2 && e.length <= 3 && e.every((x) => typeof x === 'string'), where + ' is not [ways, answer, detail]'); if (!Array.isArray(e)) continue;
    const [q, a, d = ''] = e; ok(a.length >= 2 && a.length <= 330 && d.length <= 420, `${where} is long (${a.length}, ${d.length})`); ok(!(f === 'tech' ? /[—–\u{1F300}-\u{1FAFF}]/u : /[—–!\u{1F300}-\u{1FAFF}]/u).test(a + d), where + ' has a dash, a shout or a picture'); ok(/[.?"]$/.test(a.trim()), where + ' does not end its sentence'); ok(f === 'tech' || !/\b(?:as an ai|i think|click here)\b/i.test((a + d).replace(/"[^"]*"/g, '')), where + ' has filler');
    for (const w of q.split('|').map((x) => x.trim())) { forms++; ok(/^[a-z0-9à-ÿ][a-z0-9à-ÿ %.,$/'&+-]*$/.test(w), `${where}: wording "${w}" is not plain small letters`); if (seen.has(w)) { if (seen.get(w) !== a) twice.push(w); } else seen.set(w, a); }
  }
}
// every wording finds its own line, on the phone and fast
const P = createPacks(), t0 = Date.now(); await P.warm(); const open = Date.now() - t0; let own = 0, other = [], k = 0; for (const [w, a] of seen) { if (k++ % 7) continue; const r = await P.ask(w); if (r && r.say === a) own++; else other.push(`${w} -> ${r ? r.say.slice(0, 50) : 'nothing'}`); }
const tried = own + other.length; ok(own / tried > 0.97, `only ${own} of ${tried} wordings find their own line: ${other.slice(0, 12).join(' / ')}`); ok(open < 3000, `reading the packs took ${open} ms`);
for (const q of ['how did my meeting go', 'where are my keys', 'what is on my list', 'how much did i spend', 'call my mother', 'what is the plan for tomorrow', 'who owes me money']) { const r = await P.ask(q); ok(!r, `"${q}" is about him and a pack answered: ${r && r.say}`); }
if (process.argv.includes('--list')) console.log(bad.slice(0, 400).join('\n') + '\n' + other.join('\n'));
console.log(`WEB packs: ${lines} lines, ${forms} wordings, ${n} checks, ${bad.length} red, ${own} of ${tried} tried wordings find their own line, read in ${open} ms, ${twice.length} wordings in two lines (the first one speaks)`); if (bad.length) { console.log(bad.slice(0, 25).join('\n')); process.exitCode = 1; }
