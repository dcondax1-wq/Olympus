/* JARVIS MEANING, the page's side (12-25): starts meaning-worker.js, asks it for vectors, keeps out of the way.
 *   phoneModel({ storage?, onReady(embed), onState?(state) }) -> { start(why), embed(texts) -> Promise<Float32Array[] | null>, state() }
 * The files (25 MB over the air, once) are fetched after his first question, never before and never when the phone saves data; saved files load by
 * themselves on the next visit. A start that kills the page twice (an old phone short of memory) stays off for a week: the word index answers instead.
 * loadVecs(base) -> Map(masked topic -> vector), from meaning-vecs.json (made by tools/build_meaning.mjs): the topics' own vectors come with the site. */
const FLAG = 'jarvis.meaning';
export function phoneModel(o) {
  const st = () => { try { return o.storage || localStorage; } catch (_) { return null; } }, read = () => { try { return JSON.parse(st().getItem(FLAG)) || {}; } catch (_) { return {}; } }, keep = (x) => { try { st().setItem(FLAG, JSON.stringify(x)); } catch (_) { /* private mode */ } };
  let W = null, state = 'off', why0 = '', n = 0, asked = false, held = false; const wait = new Map(), set = (s) => { state = s; try { if (o.onState) o.onState(s); } catch (_) { /* the page's own trouble */ } };
  const drop = (s) => { try { if (W) W.terminate(); } catch (_) { /* gone */ } W = null; wait.forEach((f) => f(null)); wait.clear(); set(s); };
  function embed(texts) { if (!W || state !== 'on') return Promise.resolve(null); return new Promise((ok) => { const id = ++n; wait.set(id, ok); W.postMessage({ type: 'embed', id, texts: texts.map(String) }); }); }
  const busy = () => { const W2 = globalThis, L = W2.OS_LOAD; return !!(W2.JREADY && W2.addEventListener && !W2.OS && !W2.OLYMPUS_KEY && !(L && (L.up || L.off))); };      // JARVIS's page while its engine still loads: 25 MB must not stand in the way of the 6 MB that answer him
  function start(why) {
    if (state === 'on' || state === 'loading' || state === 'failed' || typeof Worker === 'undefined') return false;
    const f = read(), saved = why !== 'question'; if (saved && !f.have) return false; if (!saved && asked) return false; if (f.tries >= 2 && Date.now() - (f.at || 0) < 7 * 864e5) return false;
    if (!saved && busy()) { if (!held) { held = true; const go = () => { if (busy()) return; removeEventListener('olympus:load', go); setTimeout(() => start('question'), 1500); }; addEventListener('olympus:load', go); } return false; }
    if (!saved) { asked = true; const c = typeof navigator !== 'undefined' && navigator.connection; if (c && c.saveData) return false; if (typeof navigator !== 'undefined' && navigator.onLine === false && !f.have) return false; }
    keep({ ...f, tries: (f.tries >= 2 ? 0 : f.tries || 0) + 1, at: Date.now() }); set('loading');
    try { W = new Worker(new URL('./meaning-worker.js?v=1', import.meta.url), { type: 'module', name: 'jarvis-meaning' }); } catch (_) { drop('failed'); return false; }
    W.onerror = () => { keep({ ...read(), tries: 0 }); drop('failed'); };
    W.onmessage = (e) => {
      const d = e.data || {}; if (d.type === 'vecs') { const f1 = wait.get(d.id), v = []; wait.delete(d.id); for (let i = 0; i < d.data.length; i += d.dim) v.push(d.data.subarray(i, i + d.dim)); if (f1) f1(v); }
      else if (d.type === 'ready') { keep({ have: true, tries: 0 }); set('on'); if (o.onReady) o.onReady(embed); }
      else if (d.type === 'none') { keep({ tries: 0 }); drop('off'); }                                         // the browser threw the files away
      else if (d.type === 'error') { if (d.id && wait.has(d.id)) { wait.get(d.id)(null); wait.delete(d.id); } else if (state === 'loading') { why0 = d.error; keep({ ...read(), tries: 0 }); drop('failed'); } }
    };
    W.postMessage({ type: 'init', saved }); return true;
  }
  return { start, embed, state: () => state, why: () => why0 };
}
export function unpack(j) {
  const m = new Map(); if (!j || j.model !== 'all-MiniLM-L6-v2-q8' || !Array.isArray(j.keys)) return m; const s = atob(j.b64), D = j.dim;
  j.keys.forEach((k, i) => { const v = new Float32Array(D); let q = 0; for (let d = 0; d < D; d++) { let x = s.charCodeAt(i * D + d); if (x > 127) x -= 256; v[d] = x; q += x * x; } q = Math.sqrt(q) || 1; for (let d = 0; d < D; d++) v[d] /= q; m.set(k, v); }); return m;
}
export async function loadVecs(get) { try { const r = await get('jarvis/meaning-vecs.json'); return unpack(r); } catch (_) { return new Map(); } }
