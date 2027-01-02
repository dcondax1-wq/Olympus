// "put milk on my shopping list" is an order (it answered "your shopping list is empty" and added nothing until 2027-01-02); "let me have a maze" goes to the workshop. node tests/test_n0102_lists.mjs
import path from 'path'; import { fileURLToPath, pathToFileURL } from 'url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public', 'jarvis'), load = (f) => import(pathToFileURL(path.join(R, f)).href);
const { createEar } = await load('ear.js'), { making } = await load('front.js'); let ok = 0, bad = 0; const check = (n, x, d) => { if (x) ok++; else { bad++; console.log('FAIL', n, '->', JSON.stringify(d)); } };
const ear = async (t) => { const o = createEar({ J: {}, now: () => Date.now(), ask: async () => null, run: async () => null }); return o.hear(t, null); };
for (const v of ['put', 'add', 'write', 'throw', 'stick', 'please put', 'can you put', 'also add']) for (const x of ['milk', 'eggs', 'milk and eggs', 'some bread']) for (const l of ['my shopping list', 'the shopping list', 'my grocery list', 'the list']) {
  const t = `${v} ${x} on ${l}`, r = await ear(t); check(t, !r || !/^what is on/.test(r.to || ''), r); if (r && r.to) check(t + ' keeps the thing', r.to.includes(x.split(' ').pop()), r);
}
for (const t of ['is there milk on the list', 'do we have eggs on the list already', 'have we got any bread on my shopping list']) { const r = await ear(t); check(t, r && r.to === 'what is on my shopping list', r); }
for (const t of ['let me have a maze', 'get me a word search', 'can i get a crossword', 'let us do a sudoku', 'give me a maze', 'get me a bingo card']) check(t, making(t) === true, making(t));
for (const t of ['let me have a minute', 'let me have the news', 'have a good day', 'get me a coffee', 'i get a word in', 'let me try that']) check(t, making(t) === false, making(t));
{ const { createSums } = await load('extra/sums.js'), go = (...L) => { const m = createSums({ now: () => Date.now() }); let r = null; for (const t of L) r = m.hear(t); return r && r.text; };
  for (const t of ['split that by 3', 'split it 3 ways', 'and split the bill between three people']) { const x = go('what is 18 percent tip on 64 dollars', t); check('tip, then ' + t, /^\$25\.17 each/.test(x || ''), x); }
  check('a plain sum still splits itself', /^\$?20\b/.test(go('what is 40 plus 20', 'split that by 3') || ''), go('what is 40 plus 20', 'split that by 3')); }
console.log(`${ok} ok, ${bad} bad`); process.exit(bad ? 1 : 0);
