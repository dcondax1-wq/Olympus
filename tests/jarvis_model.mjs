// The small language model of JARVIS's meaning finder, in node: the same code (jarvis/meaning-model.js, jarvis/ort-wasm.js) and the same three files as
// the phone's worker, checked by the same hashes. No files here = null, and the tests run on the word index (what the phone does before the download).
//   node tests/jarvis_model.mjs            downloads them once to $JARVIS_MODEL_DIR (default ~/.cache/olympus-meaning), 35 MB
//   JARVIS_MODEL=off                       pretend they are not there
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), JV = path.join(HERE, '..', 'tools', 'web_public', 'jarvis'), DIR = process.env.JARVIS_MODEL_DIR || path.join(os.homedir(), '.cache', 'olympus-meaning');
const src = fs.readFileSync(path.join(JV, 'meaning-worker.js'), 'utf8'), HF = /const HF = '([^']+)'/.exec(src)[1];
export const FILES = [...src.matchAll(/\{ k: '(\w+)', url: (HF \+ )?'([^']+)', sha: '(\w+)', size: (\d+) \}/g)].map((m) => ({ k: m[1], url: (m[2] ? HF : '') + m[3], sha: m[4], size: +m[5] }));
const ok = (f) => { try { const b = fs.readFileSync(path.join(DIR, f.k)); return b.length === f.size && crypto.createHash('sha256').update(b).digest('hex') === f.sha ? b : null; } catch (_) { return null; } };
export function fetchModel() { fs.mkdirSync(DIR, { recursive: true }); for (const f of FILES) if (!ok(f)) { execFileSync('curl', ['-sfL', '--retry', '4', '--retry-all-errors', f.url, '-o', path.join(DIR, f.k)]); if (!ok(f)) throw new Error(`${f.k}: not the file we know`); } return DIR; }
export const DIR_FILES = () => FILES.map((f) => ({ ...f, path: path.join(DIR, f.k) }));
let P = null;
/** -> { embed(texts), known } | null ; vectors already made are kept beside the files */
export function modelHere() {
  if (P) return P; return (P = (async () => {
    if (process.env.JARVIS_MODEL === 'off') return null; const b = Object.fromEntries(FILES.map((f) => [f.k, ok(f)])); if (FILES.some((f) => !b[f.k])) return null;
    const ort = await import(pathToFileURL(path.join(JV, 'ort-wasm.js')).href), { createModel } = await import(pathToFileURL(path.join(JV, 'meaning-model.js')).href);
    ort.env.wasm.numThreads = 1; ort.env.wasm.wasmPaths = { mjs: pathToFileURL(path.join(JV, 'ort-wasm-glue.js')).href }; ort.env.wasm.wasmBinary = b.wasm; ort.env.logLevel = 'error';
    const M = await createModel({ ort, vocab: JSON.parse(b.vocab.toString('utf8')).model.vocab, model: new Uint8Array(b.model) }), kept = path.join(DIR, 'vectors.json'); let mem = {}; try { mem = JSON.parse(fs.readFileSync(kept, 'utf8')); } catch (_) { mem = {}; } let more = 0;
    const embed = async (T) => { const o = []; for (const t of T) { if (!mem[t]) { mem[t] = [...(await M.embed([t]))[0]].map((x) => +x.toFixed(5)); more++; } o.push(Float32Array.from(mem[t])); } return o; };
    process.on('exit', () => { if (more) try { fs.writeFileSync(kept + process.pid, JSON.stringify(mem)); fs.renameSync(kept + process.pid, kept); } catch (_) { /* a speed-up only */ } });
    return { embed, real: M, known: M.known };
  })().catch(() => null));
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) console.log('the model is in', fetchModel());
