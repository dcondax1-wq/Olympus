// Makes the short spoken lines of JARVIS's three voices (tools/web_public/jarvis/voices/<voice>.bin + clips.json) from lines.json.
//   node tools/jarvis_voice/make_clips.mjs <folder with node_modules: kokoro-js@1.2.1> [--check]
// The model is the one the phone runs: Kokoro-82M (Apache-2.0), q8. --check: every clip is written down again by a speech recogniser
// (whisper-base.en) and the words must match, because nobody listens to 90 clips by ear. Needs ffmpeg (mp3). No key, no account.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url)), out = path.join(here, '..', 'web_public', 'jarvis', 'voices');
const req = createRequire(path.resolve(process.argv[2] || '.', 'x.js')), get = (n) => import(pathToFileURL(req.resolve(n)).href).then((m) => (m.default && typeof m.default === 'object' ? Object.assign({}, m.default, m) : m));
const L = JSON.parse(fs.readFileSync(path.join(here, 'lines.json'), 'utf8')), check = process.argv.includes('--check');
const { KokoroTTS } = await get('kokoro-js');
const tts = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', { dtype: 'q8', device: 'cpu' });
const asr = check ? await (await get('@huggingface/transformers')).pipeline('automatic-speech-recognition', 'onnx-community/whisper-base.en', { dtype: 'q8', device: 'cpu' }) : null;
const RATE = 24000, bare = (t) => t.toLowerCase().replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim();

function trim(x) {                                       // quiet ends off, 12 ms kept in front (the first word starts at once), loudness evened out
  let a = 0, b = x.length - 1; while (a < b && Math.abs(x[a]) < 0.008) a++; while (b > a && Math.abs(x[b]) < 0.004) b--;
  a = Math.max(0, a - 288); b = Math.min(x.length, b + 1800); const y = x.slice(a, b);
  let s = 0, n = 0, peak = 0; for (const v of y) { if (Math.abs(v) > 0.01) { s += v * v; n++; } peak = Math.max(peak, Math.abs(v)); }
  const g = Math.min(0.09 / Math.sqrt(s / Math.max(1, n)), 0.92 / peak), f = 120;
  for (let i = 0; i < y.length; i++) y[i] *= g * Math.min(1, i / f, (y.length - 1 - i) / (f * 4));
  return y;
}
function mp3(x) {
  const r = spawnSync('ffmpeg', ['-v', 'error', '-f', 'f32le', '-ar', String(RATE), '-ac', '1', '-i', 'pipe:0', '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', '48k', '-f', 'mp3', 'pipe:1'], { input: Buffer.from(x.buffer, x.byteOffset, x.byteLength), maxBuffer: 1 << 26 });
  if (r.status) throw new Error(String(r.stderr)); return r.stdout;
}
function to16k(x) { const n = Math.floor(x.length / 1.5), y = new Float32Array(n + 8000); for (let i = 0; i < n; i++) { const p = i * 1.5, k = p | 0; y[i + 4000] = x[k] * (1 - p + k) + (x[k + 1] || 0) * (p - k); } return y; }

fs.mkdirSync(out, { recursive: true });
const man = { v: 1, rate: RATE, type: 'audio/mpeg', made: 'Kokoro-82M (Apache-2.0)', voices: {} }; let bad = 0, all = 0;
for (const [id, voice] of Object.entries(L.voices)) {
  const parts = [], clips = []; let at = 0;
  for (const l of L.lines) {
    const a = await tts.generate(l.text, { voice, speed: 1 }), x = trim(new Float32Array(a.audio)), b = mp3(x); all++;
    if (asr) { const heard = (await asr(to16k(x))).text; if (bare(heard) !== bare(l.text)) { bad++; console.log(`${id}: "${l.text}" was heard as "${heard.trim()}"`); } }
    clips.push(Object.assign({ role: l.role, text: l.text, at, len: b.length, ms: Math.round(x.length / RATE * 1000) }, l.id ? { id: l.id } : {})); parts.push(b); at += b.length;
  }
  fs.writeFileSync(path.join(out, id + '.bin'), Buffer.concat(parts)); man.voices[id] = { kokoro: voice, file: id + '.bin', bytes: at, clips }; console.log(id, clips.length, 'clips', Math.round(at / 1024), 'KB');
}
fs.writeFileSync(path.join(out, 'clips.json'), JSON.stringify(man) + '\n');
console.log(`${all} clips, ${check ? bad + ' not heard word for word' : 'not checked'}`);
