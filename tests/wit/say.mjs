// TRY HIM (team WIT): what the wit module answers, without a browser.   node tests/wit/say.mjs "how are you" "good, you?"   one talk, line after line
//   node tests/wit/say.mjs --talks FILE   every line of FILE is a talk, its sentences parted by " > "      --at 2027-01-05T19:40   the made-up hour      "-- nobody" = not small talk, another ear answers in the page
import fs from 'node:fs';
const A = process.argv.slice(2), opt = (k) => (A.includes(k) ? A.splice(A.indexOf(k), 2)[1] : ''), file = opt('--talks'), m = new Map(); let t = new Date(opt('--at') || '2027-01-05T19:40').getTime();
globalThis.localStorage = { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, String(v)) }; const { createWit } = await import('../../tools/web_public/jarvis/wit/index.js');
for (const L of file ? fs.readFileSync(file, 'utf8').split('\n').filter((x) => x.trim() && !x.startsWith('#')).map((x) => x.split(' > ')) : [A]) {
  const W = createWit({ now: () => t, smart: () => false }); await W.ready; let last = null; console.log('---');
  for (const q of L) { t += 2e4; const r = W.hear(q, { last }) || W.chat(q); if (!r) { console.log(`> ${q}\n     -- nobody`); last = { text: 'x', intent: 'x' }; continue; } W.note(q, r); last = r; console.log(`> ${q}\n     ${r.text.replace(/\n/g, ' / ')}  [${r.intent.slice(4)}]`); }
}
