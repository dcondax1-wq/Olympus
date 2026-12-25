// ATLAS Research: the page's side of the research loop. One worker for the whole hub, started once, paused when the page is hidden.
//   research.start() · stop() · ask(text) · run(spec) · add([{ q, spec }]) · list() · reload() · status() -> { state, why, s, now }
//   window event 'atlas:research' { type: 'start' | 'done' | 'state', ... } for every REAL test: nothing is shown that did not run
// His switch: localStorage 'atlaslab.loop' = '0' keeps it off. Two open tabs: only one runs the loop (navigator.locks).
const FILES = ['journal', 'experiments', 'strategies', 'skeptic', 'unknown', 'regimes', 'briefing', 'queue', 'inbox', 'status'];
let W = null, n = 0, want = false, release = null, files = null; const wait = new Map(), st = { state: 'off', why: '', s: null, now: null };
const shell = import('./store.js').catch(() => null);          // the shell's own copy: its top bar shows 'Phone testing' only while this is true
const tell = (d) => { if (d.type === 'state') shell.then((s) => s && s.emit && s.emit('phone', { running: d.state === 'running', state: d.state, why: d.why || '' })); if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent('atlas:research', { detail: d })); };
function worker() {
  if (W) return W;
  W = new Worker(new URL('./exp.worker.js?v=1', import.meta.url), { type: 'module' });
  W.onmessage = (e) => { const m = e.data; if (m.n) { const w = wait.get(m.n); wait.delete(m.n); if (w) (m.ok ? w[0](m.r) : w[1](new Error(m.why))); return; }
    if (m.type === 'state') { st.state = m.state; st.why = m.why || ''; st.s = m.s || st.s; if (m.state !== 'running') st.now = null; } else if (m.type === 'start') st.now = { q: m.q, why: m.why, at: Date.now() }; else if (m.type === 'done') { st.s = m.state; st.now = null; } tell(m); };
  W.onerror = () => { st.state = 'error'; st.why = 'The research worker did not start on this browser.'; wait.forEach((w) => w[1](new Error(st.why))); wait.clear(); W = null; tell({ type: 'state', state: 'error', why: st.why }); };
  return W;
}
const call = (cmd, x) => new Promise((ok, no) => { const id = ++n; try { const w = worker(); wait.set(id, [ok, no]); w.postMessage({ cmd, n: id, ...x }); } catch (e) { wait.delete(id); no(e); } });
/** the hub's own research files; a missing one is just missing */
export function data(fresh) {
  if (!files || fresh) files = Promise.all(FILES.map((f) => fetch(new URL(`../data/${f}.json`, import.meta.url), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null))).then((a) => Object.fromEntries(FILES.map((f, i) => [f, a[i]])));
  return files;
}
function go() {
  if (!want || release || document.hidden) return;
  const run = () => new Promise((free) => { release = free; call('start').catch((e) => { st.state = 'waiting'; st.why = e.message; tell({ type: 'state', state: 'waiting', why: e.message }); if (release === free) release = null; free(); }); });
  if (navigator.locks) navigator.locks.request('atlas-research-loop', { ifAvailable: true }, (l) => { if (l) return run(); st.state = 'waiting'; st.why = 'Another open tab is doing the research.'; tell({ type: 'state', state: 'waiting', why: st.why }); return null; }); else run();
}
function pause() { if (release) { release(); release = null; } if (W) call('stop').catch(() => {}); }
const off = () => { try { return localStorage.getItem('atlaslab.loop') === '0'; } catch (_) { return false; } };
export const research = {
  start(force) { try { if (force) localStorage.removeItem('atlaslab.loop'); } catch (_) {} if (off() || want) return; want = true; go(); },
  stop() { want = false; try { localStorage.setItem('atlaslab.loop', '0'); } catch (_) {} pause(); st.state = 'paused'; tell({ type: 'state', state: 'paused' }); },
  ask: async (text) => call('ask', { text, data: await data() }), run: async (spec) => call('run', { spec, data: await data() }), add: (items) => call('add', { items }), list: (max) => call('list', { max }), feats: () => call('feats'), reload: () => call('reload'),
  status: () => ({ ...st, wanted: want }),
};
if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => (document.hidden ? pause() : go()));
export default research;
