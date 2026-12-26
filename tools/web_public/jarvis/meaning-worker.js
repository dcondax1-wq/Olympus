/* JARVIS MEANING, the worker (12-25): the small language model that puts his question next to the right line, on this phone.
 * Nothing he types leaves: this worker downloads three fixed files once (each checked against the SHA-256 below, then kept in the browser's cache
 * 'olympus-meaning-v1'), and then takes every way out of itself (fetch, sockets, imports) BEFORE the first question reaches it.
 * The code is all from this site; only the data files come from the public CDNs, at pinned versions:
 *   ONNX runtime (MIT)          cdn.jsdelivr.net  onnxruntime-web 1.22.0-dev  ort-wasm-simd-threaded.wasm   11.1 MB (1.8 MB over the air)
 *   all-MiniLM-L6-v2 (Apache-2) huggingface.co    Xenova/all-MiniLM-L6-v2 @ 751bff37  onnx q8 23.0 MB + tokenizer.json 0.7 MB
 * In:  { type: 'init', saved }  saved = only if the files are here already     { type: 'embed', id, texts }
 * Out: { type: 'progress', loaded, total }  { type: 'ready', ms, from }  { type: 'none' }  { type: 'vecs', id, data, dim }  { type: 'error', id?, error } */
import * as ort from './ort-wasm.js';
import { createModel } from './meaning-model.js';

const HF = 'https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/', CACHE = 'olympus-meaning-v1';
export const FILES = [
  { k: 'wasm', url: 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0-dev.20250409-89f8206ba4/dist/ort-wasm-simd-threaded.wasm', sha: 'f061472c6e77d6d50d079aacdc0ff9b63fee287ddd2cbf46cf62438d3891de2b', size: 11133407 },
  { k: 'vocab', url: HF + 'tokenizer.json', sha: 'da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0', size: 711661 },
  { k: 'model', url: HF + 'onnx/model_quantized.onnx', sha: 'afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1', size: 22972370 },
];
const post = (m, t) => self.postMessage(m, t || []), hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');
const right = async (buf, f) => buf.byteLength === f.size && hex(await crypto.subtle.digest('SHA-256', buf)) === f.sha;
const total = FILES.reduce((a, f) => a + f.size, 0), got = {}; let last = 0;
const tell = (k, n) => { got[k] = n; const t = Date.now(); if (t - last > 250) { last = t; post({ type: 'progress', loaded: Object.values(got).reduce((a, b) => a + b, 0), total }); } };

async function file(f, cache, saved) {
  const hit = cache ? await cache.match(f.url) : null; if (hit) { const b = await hit.arrayBuffer(); if (await right(b, f)) { tell(f.k, f.size); return b; } await cache.delete(f.url); }
  if (saved) return null;
  const r = await fetch(f.url, { mode: 'cors', credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store' }); if (!r.ok) throw new Error(`${f.k}: ${r.status}`);
  let b; if (r.body && r.body.getReader) { const rd = r.body.getReader(), u = new Uint8Array(f.size); let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; if (n + value.length > f.size) throw new Error(`${f.k}: too long`); u.set(value, n); n += value.length; tell(f.k, n); } b = u.buffer; if (n !== f.size) throw new Error(`${f.k}: cut off`); } else b = await r.arrayBuffer();
  if (!(await right(b, f))) throw new Error(`${f.k}: not the file we know`);
  if (cache) try { await cache.put(f.url, new Response(b.slice(0), { headers: { 'content-type': 'application/octet-stream' } })); } catch (_) { /* no room: again next time */ } return b;
}
/** after the files are in, this worker has no way to reach any network: his words cannot leave it */
export function seal(g) {
  const no = () => { throw new Error('sealed'); }, dead = ['fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'WebTransport', 'importScripts', 'Worker', 'SharedWorker', 'BroadcastChannel', 'Request', 'RTCPeerConnection', 'caches', 'indexedDB'];
  for (let o = g; o && o !== Object.prototype; o = Object.getPrototypeOf(o)) for (const k of dead) if (Object.prototype.hasOwnProperty.call(o, k)) try { Object.defineProperty(o, k, { value: k === 'caches' || k === 'indexedDB' ? undefined : no, writable: false, configurable: false }); } catch (_) { try { o[k] = no; } catch (__) { /* the check below decides */ } }
  try { if (g.navigator) Object.defineProperty(Object.getPrototypeOf(g.navigator), 'sendBeacon', { value: no }); } catch (_) { /* workers have none */ }
  return dead.every((k) => typeof g[k] === 'undefined' || g[k] === no);
}
let M = null, busy = null;
async function init(saved) {
  const t0 = Date.now(); let cache = null; try { cache = await caches.open(CACHE); } catch (_) { cache = null; }
  const b = {}; for (const f of FILES) { b[f.k] = await file(f, cache, saved); if (!b[f.k]) { post({ type: 'none' }); return; } }
  ort.env.wasm.numThreads = 1; ort.env.wasm.proxy = false; ort.env.wasm.wasmPaths = { mjs: new URL('./ort-wasm-glue.js', import.meta.url).href }; ort.env.wasm.wasmBinary = b.wasm; ort.env.logLevel = 'error';
  const m = await createModel({ ort, vocab: JSON.parse(new TextDecoder().decode(b.vocab)).model.vocab, model: new Uint8Array(b.model) }); await m.embed(['warm up']);
  if (!seal(self)) throw new Error('could not be sealed'); M = m; post({ type: 'ready', ms: Date.now() - t0, from: saved ? 'saved' : 'net' });
}
let chain = Promise.resolve();
if (typeof self !== 'undefined' && typeof self.postMessage === 'function' && typeof document === 'undefined') self.onmessage = (e) => {
  const d = e.data || {};
  if (d.type === 'init') { if (M) { post({ type: 'ready', ms: 0, from: 'saved' }); return; } if (!busy) busy = init(!!d.saved).catch((x) => post({ type: 'error', error: String((x && x.message) || x).slice(0, 200) })).then(() => { busy = null; }); return; }
  if (d.type === 'embed') chain = chain.then(async () => {
    try { if (!M) throw new Error('not ready'); const v = await M.embed(d.texts), n = v.length ? v[0].length : 0, all = new Float32Array(v.length * n); v.forEach((x, i) => all.set(x, i * n)); post({ type: 'vecs', id: d.id, data: all, dim: n }, [all.buffer]); }
    catch (x) { post({ type: 'error', id: d.id, error: String((x && x.message) || x).slice(0, 200) }); }
  });
};
