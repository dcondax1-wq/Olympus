// THE BRAIN ITSELF, in a worker: the page stays smooth and can end it at any moment (that frees all its memory). Started only by device.js.
//   in   { t: 'load', rec, mayFetch, mb }   { t: 'ask', n, messages, max, warmth }   { t: 'stop' }
//   out  { t: 'progress', phase: 'start' | 'download' | 'load', p }   { t: 'ready' }   { t: 'words', n, d }   { t: 'done', n, why }   { t: 'error', n?, kind }
// THE DOOR: before the library is even loaded, every way out of this worker is closed. What stays open: plain GETs of the model's own files at the places in models.js, only while it loads,
// and only when he tapped (mayFetch). Once it is ready nothing gets out at all, so his words cannot leave, whatever the library does.
import { PLACES } from './models.js?v=1';
let open = false, engine = null, stopped = false;
const inside = (u) => /^(?:data|blob):/.test(u), may = (u) => { const x = new URL(u, self.location.href); return open && !x.search && !x.username && PLACES.some((p) => x.href.startsWith(p)); };
const shut = (u) => new TypeError(`closed: ${String(u).slice(0, 80)}`), bare = { credentials: 'omit', referrerPolicy: 'no-referrer' };
const url = (r) => (r && typeof r === 'object' && 'url' in r ? r.url : String(r)), plain = (r, o) => !((o && ((o.method && o.method !== 'GET') || o.body || o.headers)) || (r && typeof r === 'object' && r.method && r.method !== 'GET'));
const fetch0 = self.fetch.bind(self);
self.fetch = (r, o) => (inside(url(r)) ? fetch0(r, o) : plain(r, o) && may(url(r)) ? fetch0(new Request(r, { ...(o || {}), ...bare })) : Promise.reject(shut(url(r))));
/** a file of the model into the browser's storage, counted while it comes (the library itself only says "done" per file, and the first one is 155 MB). A line that breaks is tried twice more */
let came = 0, whole = 0, told = 0; const count = (n) => { came += n; if (whole && performance.now() - told > 250) { told = performance.now(); say({ t: 'progress', phase: 'download', p: Math.min(0.999, came / whole) }); } };
if (self.Cache) {
  const P = self.Cache.prototype, add = P.add, put = P.put;
  P.add = async function (r) {
    if (!plain(r) || !may(url(r))) throw shut(url(r)); const sig = r && r.signal;
    for (let k = 0; ; k++) {
      let got = 0; try {
        const a = await fetch0(new Request(r, bare)); if (!a.ok) throw Object.assign(new TypeError(`status ${a.status}`), { final: a.status < 500 && a.status !== 429 }); if (!a.body || !self.TransformStream) { await add.call(this, new Request(r, bare)); return; }
        await put.call(this, r, new Response(a.body.pipeThrough(new TransformStream({ transform(c, t) { got += c.byteLength; count(c.byteLength); t.enqueue(c); } })), { status: 200, headers: a.headers })); return;
      } catch (e) { came -= got; if ((sig && sig.aborted) || (e && (e.final || e.name === 'QuotaExceededError')) || k > 1) throw e; await new Promise((ok) => setTimeout(ok, 1500 * (k + 1))); }
    }
  };
  P.addAll = function (L) { return Promise.all([...L].map((r) => this.add(r))).then(() => undefined); };
}
for (const k of ['XMLHttpRequest', 'WebSocket', 'WebSocketStream', 'EventSource', 'WebTransport', 'importScripts', 'Worker', 'RTCPeerConnection']) try { Object.defineProperty(self, k, { value: undefined, configurable: false, writable: false }); } catch (e) { /* not here anyway */ }
for (const k of ['log', 'info', 'debug', 'warn', 'error']) console[k] = () => {};          // the library prints what it does; his words have no place in a log

const kind = (e) => { const s = `${(e && e.name) || ''} ${(e && e.message) || e || ''}`; return /closed:/.test(s) ? 'gone' : /f16/i.test(s) ? 'chip' : /quota|storage full|exceeded.*storage/i.test(s) ? 'space' : /memory|device ?lost|DeviceLost|allocation|OOM|exceeds limit/i.test(s) ? 'memory' : /WebGPU|adapter/i.test(s) ? 'chip' : /fetch|network|load failed|Failed to|cache|status|integrity/i.test(s) ? 'net' : 'other'; };
const say = (m) => self.postMessage(m);
async function load({ rec, mayFetch, mb }) {
  open = !!mayFetch; whole = mayFetch ? (mb || 0) * 1e6 : 0; came = 0;
  try {
    say({ t: 'progress', phase: 'start', p: 0 });
    const W = await import('./lib/webllm.js?v=1');
    engine = new W.MLCEngine({ appConfig: { cacheBackend: 'cache', model_list: [rec] }, logLevel: 'SILENT', initProgressCallback: (r) => { const k = /^Fetching/.test(r.text || '') ? 'download' : /^Loading/.test(r.text || '') ? 'load' : 'start'; say({ t: 'progress', phase: k, p: Math.max(0, Math.min(1, Number(r.progress) || 0)) }); } });
    await engine.reload(rec.model_id); open = false; say({ t: 'ready' });
  } catch (e) { open = false; engine = null; say({ t: 'error', kind: kind(e) }); }
}
async function ask({ n, messages, max, warmth }) {
  if (!engine) { say({ t: 'error', n, kind: 'gone' }); return; }
  stopped = false; let why = 'end', held = '', at = 0; const out = (last) => { if (held && (last || performance.now() - at > 45)) { say({ t: 'words', n, d: held }); held = ''; at = performance.now(); } };
  try {
    const S = await engine.chat.completions.create({ stream: true, messages, max_tokens: max || 400, temperature: warmth == null ? 0.7 : warmth, top_p: 0.8, frequency_penalty: 0.3, extra_body: { enable_thinking: false } });
    for await (const c of S) { const x = c.choices && c.choices[0]; if (x) { held += (x.delta && x.delta.content) || ''; if (x.finish_reason) why = x.finish_reason === 'length' ? 'long' : why; } out(); }          // always read to its end: a stream that is left open keeps the engine busy
    out(true); say({ t: 'done', n, why: stopped ? 'stopped' : why });
  } catch (e) { say({ t: 'error', n, kind: kind(e) }); }
}
self.onmessage = (e) => { const m = e.data || {}; if (m.t === 'load') load(m); else if (m.t === 'ask') ask(m); else if (m.t === 'stop' && engine) { stopped = true; try { engine.interruptGenerate(); } catch (x) { /* nothing runs */ } } };
