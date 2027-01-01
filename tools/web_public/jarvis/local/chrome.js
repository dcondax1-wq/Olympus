// THE BROWSER'S OWN BRAIN: `LanguageModel` (Chrome 148+ on a Mac, Windows, Linux; Edge has a preview with the same names). Not on iPhone or Android (developer.chrome.com/docs/ai/prompt-api, read 2027-01-01).
// The browser fetched and keeps the model; "No data is sent to Google or any third party when using the model" (developer.chrome.com/docs/ai/get-started). It works on the page only, not in a worker.
//   createBrowserBrain({ LM, nav, save, saved }) -> { state, p, look(), turnOn(), turnOff(), ask(messages, { onWords, signal, max }) -> Promise<{ text, why }>, warm(), rest() }
//   state   'none' not in this browser | 'off' it can be fetched, or he switched it off | 'loading' the browser fetches it | 'ready'
const LANG = [['en', 'es'], ['en'], null];          // his English, and Spanish when it is there; a browser that does not know the option gets none
const opts = (L) => (L ? { expectedInputs: [{ type: 'text', languages: L }], expectedOutputs: [{ type: 'text', languages: L }] } : {});
/** the pages do not say if a piece is the new words or all words so far: both are read. All words so far = every piece begins with the one before */
export function joiner() { let all = '', last = null, grows = true, n = 0; return (c) => { c = String(c == null ? '' : c); if (last !== null && !(c.startsWith(last) && c.length >= last.length)) grows = false; all += c; last = c; n++; return grows && n > 1 && c ? c : all; }; }

/** a promise of the browser's, never waited for without an end: it can hang (GUARD 01-01) */
const soon = (x, ms, signal) => new Promise((ok, no) => { let t = 0; const bye = () => end(no, new DOMException('stopped', 'AbortError')), end = (f, v) => { clearTimeout(t); if (signal) signal.removeEventListener('abort', bye); f(v); }; t = setTimeout(() => end(no, new DOMException('no answer', 'TimeoutError')), ms); if (signal) { if (signal.aborted) bye(); else signal.addEventListener('abort', bye, { once: true }); } Promise.resolve(x).then((v) => end(ok, v), (e) => end(no, e)); });
export function createBrowserBrain({ LM, nav = {}, off = false, tell = () => {} } = {}) {
  let state = 'none', p = 0, o = {}, base = null, baseFor = '', why = '', isOff = off; const set = (s, q) => { state = s; if (q != null) p = q; tell(); };
  async function look() {
    if (!LM || typeof LM.availability !== 'function') return set('none');
    for (const L of LANG) { const a = await soon(Promise.resolve().then(() => LM.availability(opts(L))), 3000).catch((e) => (e && e.name === 'TimeoutError' ? 'hangs' : 'unavailable')); if (a === 'hangs') break; if (a === 'unavailable' || a === 'no') continue; o = opts(L); raw = a; set(a === 'available' && !isOff ? 'ready' : 'off'); return state; }
    set('none'); return state;
  }
  let raw = '';
  const make = (sys, more) => LM.create({ ...o, ...(sys ? { initialPrompts: [{ role: 'system', content: sys }] } : {}), ...(more || {}) });
  /** his tap. The browser may need to fetch its model first (some GB, its own copy, shared by every site) and only starts right after a tap */
  async function turnOn({ signal } = {}) {
    isOff = false; why = ''; if (state === 'none') return false; if (raw === 'available') { set('ready'); return true; }
    set('loading', 0);
    try { const s = await make('', { signal, monitor(m) { m.addEventListener('downloadprogress', (e) => set('loading', Math.max(p, Math.min(1, Number(e.loaded) / (e.total > 1 ? e.total : 1) || 0)))); } }); if (s.destroy) s.destroy(); raw = 'available'; set('ready', 1); return true; }
    catch (e) { const n = (e && e.name) || ''; why = n === 'AbortError' ? 'stopped' : n === 'NotAllowedError' || n === 'InvalidStateError' ? 'tap' : n === 'NetworkError' ? 'net' : 'other'; set('off'); return false; }
  }
  let waking = null, wakeFor = ''; const rest = () => { waking = null; if (base) try { base.destroy(); } catch (e) { /* gone */ } base = null; baseFor = ''; };
  function turnOff() { isOff = true; rest(); if (state !== 'none') set('off'); }
  /** one waking for everybody who asks meanwhile; who stops waiting does not stop it. A minute without an answer: it is off until his next tap */
  async function warm(sys, signal) {
    if (state !== 'ready') return null; if (base && baseFor === sys) return base;
    if (!waking || wakeFor !== sys) { rest(); wakeFor = sys; const w = soon(make(sys), 60000).then((s) => { if (waking !== w) { if (s.destroy) s.destroy(); throw new DOMException('another one', 'AbortError'); } waking = null; base = s; baseFor = sys; return s; }, (e) => { if (waking === w) { waking = null; if (e && e.name === 'TimeoutError') { why = 'slow'; set('off'); } } throw e; }); waking = w; w.catch(() => {}); }
    return soon(waking, 61000, signal);
  }
  async function ask(messages, { onWords = () => {}, signal, max = 420 } = {}) {
    const sys = messages[0] && messages[0].role === 'system' ? messages[0].content : '', talk = messages.filter((m) => m.role !== 'system'), q = talk[talk.length - 1].content, before = talk.slice(0, -1); let s = null, text = '';
    try {
      const b = await warm(sys, signal); if (typeof b.clone === 'function' && (!before.length || typeof b.append === 'function')) { s = await soon(b.clone(signal ? { signal } : undefined), 15000, signal); if (before.length) await s.append(before); }          // the standing words are read once, not with every question
      else s = await LM.create({ ...o, initialPrompts: [...(sys ? [{ role: 'system', content: sys }] : []), ...before], ...(signal ? { signal } : {}) });
      const add = joiner(), R = s.promptStreaming(q, signal ? { signal } : {}).getReader();
      for (;;) { const { value, done } = await R.read(); if (done) break; const t = add(value); text = t; if (onWords(t) === false) { R.cancel().catch(() => {}); return { text, why: 'enough' }; } if (t.length > max * 6) { R.cancel().catch(() => {}); return { text, why: 'long' }; } }          // the browser's brain takes no limit of its own
      return { text, why: 'end' };
    } catch (e) { if (e && e.name === 'AbortError') return { text, why: 'stopped' }; rest(); throw e; } finally { if (s) try { s.destroy(); } catch (e) { /* gone */ } }
  }
  return { look, turnOn, turnOff, ask, warm, rest, get state() { return state; }, get p() { return p; }, get why() { return why; }, get off() { return isOff; }, name: /\bEdg\//.test(nav.userAgent || '') ? 'Edge' : 'Chrome', get size() { return raw === 'available' ? 0 : 1; } };
}
