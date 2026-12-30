// The voice itself, off the page's own thread. say.js starts one of these per size and talks to nobody else.
//   in   { t: 'load', what: 'small' | 'big', voice }   { t: 'say', id, voice, text }   { t: 'stop', id }
//   out  { t: 'got', got, of }  { t: 'ready', voice, pace }  { t: 'pcm', id, pcm }  { t: 'end', id, work, secs }  { t: 'fail', id, why }
// pace = seconds of work for one second of speech, measured here on this device. Everything runs on the device: the words never leave it.
import { voiceOf, BIG, get } from './voices/voices.js';
import { trimmer, RATE } from './say-dsp.js';

const post = (m, move) => self.postMessage(m, move || []), stopped = new Set(), here = (p) => fetch(new URL('./voices/' + p, import.meta.url)).then((r) => { if (!r.ok) throw new Error(p); return r.arrayBuffer(); });
const turn = new MessageChannel(), waiting = []; turn.port1.onmessage = () => waiting.shift()(); const breathe = () => new Promise((ok) => { waiting.push(ok); turn.port2.postMessage(0); });          // lets a 'stop' in between two pieces
let what = '', pace = 0, chain = Promise.resolve();
const progress = (files) => { const got = files.map(() => 0), of = files.reduce((n, x) => n + x.bytes, 0); return files.map((x, i) => get(x, (n) => { got[i] = n; post({ t: 'got', got: got.reduce((a, b) => a + b, 0), of }); })); };

// ---------------------------------------------------------------- small: words -> sounds (misaki) -> speech (pdn), one engine per voice
const small = {
  eng: {}, read: null,
  async load(v) {
    if (this.eng[v]) return this.eng[v];
    const [{ createEngine, relaxedSimdSupported }, sounds] = await Promise.all([import('./voices/pdn.mjs'), this.read || (this.read = this.front())]); void sounds;
    const [bytes] = await Promise.all(progress([voiceOf(v).small]));
    return (this.eng[v] = await createEngine(bytes, { wasm: await here(relaxedSimdSupported() ? 'pdn_r.wasm' : 'pdn.wasm'), warmup: true }));
  },
  async front() {
    const [P, T, E, M, lex, net, tok] = await Promise.all([import('./voices/plx3.mjs'), import('./voices/tokenizer.mjs'), import('./voices/espeak_chain.mjs'), import('./voices/misaki_lite.mjs'), here('us_neon.plx3'), here('plx3_nn.wasm'), here('tokenizer.json')]);
    await T.loadTokenizer(JSON.parse(new TextDecoder().decode(tok))); E.setEspeak(async () => ({ phonemize: async (t) => t }));            // no word reaches it: the lexicon guesses new ones itself
    M.useFullLexicon(P.parsePlx3(new Uint8Array(lex), { wasmBytes: new Uint8Array(net) }), { get: () => undefined, has: () => false, raw: () => undefined });
    this.ids = async (text) => T.tokenize(await M.g2p(text)).slice(0, 512);
  },
  async *speak(v, text) { const e = await this.load(v), ids = await this.ids(text); yield* e.stream(ids, 1, 16, 40); },
};
// ---------------------------------------------------------------- big: Phonon, one 80 ms piece at a time
const big = {
  m: null, voices: {},
  async load(v) {
    if (!this.m) this.m = (async () => {
      const [{ relaxedSimdSupported }, W] = await Promise.all([import('./voices/pdn.mjs'), import('./voices/phonon_tts.js')]);
      const [wasm, model, words, config, one] = await Promise.all(progress([relaxedSimdSupported() ? BIG.chrome : BIG.safari, BIG.model, BIG.words, BIG.config, voiceOf(v).big]));
      await W.default({ module_or_path: wasm }); const m = await W.Model.load(model, words, config, 'q8', 'en', undefined, undefined, 'cpu');
      this.voices[v] = m.add_voice(one); await m.flush(); return m;
    })().catch((e) => { this.m = null; throw e; });
    const m = await this.m; if (this.voices[v] === undefined) { this.voices[v] = m.add_voice(await get(voiceOf(v).big)); await m.flush(); } return m;
  },
  async *speak(v, text) {
    const m = await this.load(v); m.start_generation(this.voices[v], text, 0.3, 7n);
    try { while (m.next_chunk() !== undefined) for (let p; (p = await m.generation_step()) !== undefined;) yield p; } finally { m.stop_generation(); }
  },
};
const engine = () => (what === 'big' ? big : small);

/** one sentence; mute = only to measure the pace */
async function speak(id, v, text, mute) {
  const cut = trimmer(), send = (p) => { if (p.length && !mute) post({ t: 'pcm', id, pcm: p }, [p.buffer]); secs += p.length / RATE; }; let work = 0, secs = 0, t = performance.now();
  for await (const p of engine().speak(v, text)) { work += performance.now() - t; if (stopped.has(id)) break; send(cut.push(p)); await breathe(); if (stopped.has(id)) break; t = performance.now(); }
  const cutShort = stopped.delete(id); if (!cutShort) send(cut.end(/[,;:]$/.test(text) ? 0.14 : 0.36));
  if (secs > 0.6) { const now = work / 1000 / secs; pace = pace ? pace * 0.7 + now * 0.3 : now; } return { work, secs };
}
self.onmessage = ({ data: d }) => {
  if (d.t === 'stop') { stopped.add(d.id); return; }
  chain = chain.then(async () => {
    try {
      if (d.t === 'load') { what = d.what; await engine().load(d.voice); if (!pace) await speak(-1, d.voice, 'Good evening. All systems are running.', true); post({ t: 'ready', voice: d.voice, pace }); }
      else { if (stopped.delete(d.id)) return; const r = await speak(d.id, d.voice, d.text); post({ t: 'end', id: d.id, pace, ...r }); }
    } catch (e) { post({ t: 'fail', id: d.id, why: String((e && e.message) || e).slice(0, 160) }); }
  });
};
