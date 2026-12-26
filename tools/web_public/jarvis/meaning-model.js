/* JARVIS MEANING, the model part (12-25): text -> a list of 384 numbers that sits close to other texts of the same meaning. Pure: no network, no
 * storage, no DOM. The worker (meaning-worker.js) and the node tests run this same file with the same runtime, so a score here is a score on the phone.
 *   createTokenizer(vocab) -> { ids(text, max), known(word) }     vocab = the "vocab" object of the model's tokenizer.json (BERT, lower case)
 *   createModel({ ort, vocab, model, pool }) -> Promise<{ embed(texts) -> Promise<Float32Array[]>, known }>
 * Model: all-MiniLM-L6-v2 (sentence-transformers, Apache-2.0; ONNX q8 by Xenova, Apache-2.0). Runtime: onnxruntime-web (MIT). */

const isPunct = (c) => (c >= 33 && c <= 47) || (c >= 58 && c <= 64) || (c >= 91 && c <= 96) || (c >= 123 && c <= 126);
const split = (text) => {
  const s = String(text == null ? '' : text).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); let o = '';
  for (const ch of s) { const c = ch.codePointAt(0); if (c === 0 || c === 0xfffd) continue; o += c < 33 || c === 160 ? ' ' : isPunct(c) || /[\u2010-\u2027\u2030-\u205e\u00a1-\u00bf\u3000-\u303f]/.test(ch) || (c >= 0x4e00 && c <= 0x9fff) ? ` ${ch} ` : ch; }
  return o.split(/\s+/).filter(Boolean);
};
export function createTokenizer(vocab) {
  const V = vocab instanceof Map ? vocab : new Map(Object.entries(vocab)), UNK = V.get('[UNK]'), CLS = V.get('[CLS]'), SEP = V.get('[SEP]');
  const piece = (w) => {
    if (w.length > 100) return [UNK]; const out = []; let a = 0;
    while (a < w.length) { let b = w.length, id; while (b > a) { id = V.get((a ? '##' : '') + w.slice(a, b)); if (id !== undefined) break; b--; } if (id === undefined) return [UNK]; out.push(id); a = b; }
    return out;
  };
  return { known: (w) => V.has(String(w).toLowerCase()), ids(text, max) { const o = [CLS]; for (const w of split(text)) for (const id of piece(w)) { if (o.length >= (max || 64) - 1) break; o.push(id); } o.push(SEP); return o; } };
}
export async function createModel(x) {
  const T = createTokenizer(x.vocab), ort = x.ort, S = await ort.InferenceSession.create(x.model, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
  async function batch(texts) {
    const l = texts.map((t) => T.ids(t, 64)), n = Math.max(...l.map((a) => a.length)), B = l.length, ids = new BigInt64Array(B * n), mask = new BigInt64Array(B * n), seg = new BigInt64Array(B * n);
    l.forEach((a, i) => a.forEach((id, j) => { ids[i * n + j] = BigInt(id); mask[i * n + j] = 1n; }));
    const r = await S.run({ input_ids: new ort.Tensor('int64', ids, [B, n]), attention_mask: new ort.Tensor('int64', mask, [B, n]), token_type_ids: new ort.Tensor('int64', seg, [B, n]) });
    const h = r.last_hidden_state, D = h.dims[2], d = h.data, out = [];
    for (let i = 0; i < B; i++) {
      const v = new Float32Array(D), m = x.pool === 'cls' ? 1 : l[i].length; for (let j = 0; j < m; j++) { const o = (i * n + j) * D; for (let k = 0; k < D; k++) v[k] += d[o + k]; }
      let q = 0; for (let k = 0; k < D; k++) q += v[k] * v[k]; q = Math.sqrt(q) || 1; for (let k = 0; k < D; k++) v[k] /= q; out.push(v);
    }
    return out;
  }
  // q8 "dynamic" quantisation scales by the whole batch: one text at a time gives the same vector every time, whatever its neighbours are
  let line = Promise.resolve();                                      // the runtime takes one run at a time: the others wait
  const one = (t) => { const p = line.then(() => batch([t])).then((v) => v[0]); line = p.catch(() => {}); return p; };
  async function embed(texts) { const out = []; for (const t of texts) out.push(await one(t)); return out; }
  return { embed, known: T.known };
}
