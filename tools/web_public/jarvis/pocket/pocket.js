// JARVIS's engine on this phone: the same window.OS as on the Mac (os/os.js), answered by a worker in this page (worker.js). Records stay in this phone's own storage.
//   pocket() -> Promise<OS | null>     OS = { phone: true, agent, get(path), post(path, body), run(tool, args), say(text), el, ago, on(fn) }     null = this device cannot (old browser), or it is switched off
// fn hears { ev: 'load', part, text } while it starts, { ev: 'up', tools, ms } and { ev: 'moved' } when a mission took a step.
import { PROVIDERS, MODELS, ORDER } from '../agent.js?v=13';
const V = '?v=c6159264', can = () => typeof Worker === 'function' && typeof WebAssembly === 'object' && typeof indexedDB === 'object' && !(navigator.deviceMemory && navigator.deviceMemory < 3);
let made = null; const ears = new Set();
function keys() {
  try { const s = JSON.parse(localStorage.getItem('jarvis.smart') || '{}'); if (s.on === false) return { keys: {}, models: {}, urls: {} }; const models = {}; for (const id of ORDER.think) { const m = MODELS[id]; (models[m.p] = models[m.p] || []).push(m.id); } if (s.models) for (const p in s.models) models[p] = [s.models[p], ...(models[p] || [])]; return { keys: s.keys || {}, models, urls: Object.fromEntries(Object.entries(PROVIDERS).map(([k, v]) => [k, v.url])), order: [s.provider, 'groq', 'gemini', 'openrouter', 'anthropic'].filter((x, i, a) => x && a.indexOf(x) === i) }; } catch (e) { return { keys: {}, models: {}, urls: {} }; }
}
export function pocket({ agent = 'jarvis' } = {}) {
  if (made) return made; if (!can()) return Promise.resolve(null);
  return (made = new Promise((ok) => {
    let w, n = 0; const wait = new Map(); try { w = new Worker(new URL('worker.js' + V, import.meta.url), { type: 'module', name: 'jarvis' }); } catch (e) { return ok(null); }
    const send = (m) => new Promise((r) => { m.id = ++n; wait.set(m.id, r); w.postMessage(m); }), fail = () => { for (const r of wait.values()) r({ ok: false, off: true, say: 'The engine on this phone stopped. Open the page again.' }); wait.clear(); };
    w.onmessage = ({ data: m }) => { if (m.ev) { ears.forEach((f) => { try { f(m); } catch (e) { /* one ear */ } }); return; } const r = wait.get(m.id); wait.delete(m.id); if (r) r(m.r); }; w.onerror = (e) => { e.preventDefault(); fail(); ok(null); };
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
    const ago = (t) => { const s = Math.max(0, Date.now() / 1000 - t); return s < 60 ? 'now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : new Date(t * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); };
    let was = ''; const same = () => { const k = keys(), t = JSON.stringify(k); if (t !== was) { was = t; w.postMessage({ keys: k }); } };
    const post = (path, body) => { same(); return send({ method: 'POST', path, body: { agent, ...body } }); };
    const OS = { phone: true, agent, get: (path) => send({ method: 'GET', path }), post, run: (tool, args) => post('run', { tool, args: args || {} }), say: (text) => post('say', { text }), el, ago, on: (f) => { ears.add(f); return () => ears.delete(f); } };
    const k = keys(); was = JSON.stringify(k); send({ up: { keys: k } }).then((r) => { if (!r.ok) { made = null; w.terminate(); return ok(null); } OS.tools = r.tools; ok(OS); });
    addEventListener('visibilitychange', () => { if (document.hidden) w.postMessage({ save: true }); }); addEventListener('pagehide', () => w.postMessage({ save: true }));
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {}); } catch (e) { /* it still keeps them */ }
  }));
}
export const hear = (f) => { ears.add(f); return () => ears.delete(f); };
