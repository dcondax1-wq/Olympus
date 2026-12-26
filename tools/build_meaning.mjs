// The topics' own vectors for JARVIS's meaning finder: tools/web_public/jarvis/meaning-vecs.json (read by jarvis/meaning-phone.js when the model loads).
//   node tests/jarvis_model.mjs        once: the model's files, 35 MB, to ~/.cache/olympus-meaning
//   node tools/build_meaning.mjs       after new topics in jarvis/book.js or new wordings in jarvis/meaning-ask.json (about a minute the first time)
// A topic that is not in the file still works: the phone makes its vector itself. The file holds only topics of the PUBLIC site files, with every account,
// company and day taken out of the words; a private line never gets in.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools', 'web_public'), JV = path.join(WEB, 'jarvis'), OUT = path.join(JV, 'meaning-vecs.json');
const mod = (p) => import(pathToFileURL(p).href), text = async (p) => { try { return fs.readFileSync(path.join(WEB, p), 'utf8'); } catch (_) { return null; } }, json = async (p) => { try { return JSON.parse(await text(p)); } catch (_) { return null; } };
export async function topics() {
  const [{ createReachPack }, { createBook }, { createMeaning }] = await Promise.all([mod(path.join(JV, 'reach.js')), mod(path.join(JV, 'book.js')), mod(path.join(JV, 'meaning.js'))]);
  const m = new Map(), storage = { length: 0, key: () => null, getItem: () => null, setItem() {}, removeItem() {} };
  const R = createReachPack({ getJSON: json, getText: text, storage, live: () => null, now: () => Date.now(), botName: 'Zlarior' });
  const M = createMeaning({ book: createBook(R.C), asks: () => json('jarvis/meaning-ask.json') }), L = await M.read();
  for (const x of L) if (!x.line.private) x.g.phr.forEach((p) => m.set(p, 1)); return [...m.keys()].sort();
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { modelHere } = await mod(path.join(ROOT, 'tests', 'jarvis_model.mjs')), M = await modelHere(); if (!M) { console.error('The model is not here: node tests/jarvis_model.mjs'); process.exit(2); }
  const keys = await topics(), dim = 384, b = new Int8Array(keys.length * dim);
  for (let i = 0; i < keys.length; i++) { const v = (await M.embed([keys[i]]))[0]; let mx = 0; for (const x of v) mx = Math.max(mx, Math.abs(x)); for (let d = 0; d < dim; d++) b[i * dim + d] = Math.round(127 * v[d] / mx); }
  fs.writeFileSync(OUT, JSON.stringify({ v: 1, model: 'all-MiniLM-L6-v2-q8', dim, keys, b64: Buffer.from(b.buffer).toString('base64') })); console.log(`${keys.length} topics, ${(fs.statSync(OUT).size / 1e6).toFixed(2)} MB`);
}
