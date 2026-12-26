// Deep Field: the page's side of the research loop. One worker for the whole hub, started once, paused when the page is hidden.
//   research.start() · stop() · ask(text) · run(spec) · add([{ q, spec }]) · list() · reload() · status() -> { state, why, s, now }
//   window event 'deepfield:research' { type: 'start' | 'done' | 'state', ... } for every REAL test: nothing is shown that did not run
// His switch and speed: Settings, 'phone.budget' { on, perMinute, perVisit } (localStorage 'deepfield.phone.budget'). On until he turns it off.
// Two open tabs: only one runs the loop (navigator.locks).
const FILES = ['journal', 'experiments', 'strategies', 'skeptic', 'unknown', 'regimes', 'briefing', 'queue', 'inbox', 'status'];
let W = null, n = 0, want = false, release = null, files = null; const wait = new Map(), st = { state: 'off', why: '', s: null, now: null };
const shell = import('./store.js').catch(() => null);          // the shell's own copy: its top bar shows 'Phone testing' only while this is true
const tell = (d) => { shell.then((s) => s && s.emit && s.emit('phone', { running: st.state === 'running', state: st.state, why: st.why || '', now: st.now ? st.now.q : st.lastQ ? 'last one: ' + st.lastQ : '', done: st.s ? st.s.visit : undefined })); if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent('deepfield:research', { detail: d })); };
function worker() {
  if (W) return W;
  W = new Worker(new URL('./exp.worker.js?v=1', import.meta.url), { type: 'module' });
  W.onmessage = (e) => { const m = e.data; if (m.n) { const w = wait.get(m.n); wait.delete(m.n); if (w) (m.ok ? w[0](m.r) : w[1](new Error(m.why))); return; }
    if (m.type === 'state') { st.state = m.state; st.why = m.why || ''; st.s = m.s || st.s; if (m.state !== 'running') st.now = null; } else if (m.type === 'start') st.now = { q: m.q, why: m.why, at: Date.now() }; else if (m.type === 'done') { st.s = m.state; st.lastQ = m.exp && m.exp.q; st.now = null; } tell(m); };
  W.onerror = () => { st.state = 'error'; st.why = 'The research worker did not start on this browser.'; wait.forEach((w) => w[1](new Error(st.why))); wait.clear(); W = null; tell({ type: 'state', state: 'error', why: st.why }); };
  return W;
}
const call = (cmd, x) => new Promise((ok, no) => { const id = ++n; try { const w = worker(); wait.set(id, [ok, no]); w.postMessage({ cmd, n: id, ...x }); } catch (e) { wait.delete(id); no(e); } });
/** the hub's own research files; a missing one is just missing */
export function data(fresh) {
  if (!files || fresh) files = Promise.all(FILES.map((f) => fetch(new URL(`../data/${f}.json`, import.meta.url), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null))).then((a) => Object.fromEntries(FILES.map((f, i) => [f, a[i]])));
  return files;
}
const KEY = 'deepfield.phone.budget', BASE = { on: true, perMinute: 20, perVisit: 300 }; let fresh = false, seeded = false;
function budget(o) {
  let b = null; try { b = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (_) { /* blocked storage: the usual pace */ }
  const r = { ...BASE, ...(b || {}), ...(o || {}) }; if (!b || o) { try { localStorage.setItem(KEY, JSON.stringify(r)); } catch (_) { /* same */ } } return r;
}
/** what waits for a test: questions he saved in the Lab first, then the ideas from the research inbox */
async function seed() {
  fresh = false; if (seeded) return; seeded = true; const d = await data(); let own = []; try { own = JSON.parse(localStorage.getItem('deepfield.queue') || '[]'); } catch (_) { /* none */ }
  const a = own.map((x) => ({ q: x.q || x.title, spec: x.spec || (x.where && x.outcome ? x : null), prio: 4, why: 'you saved it in the Lab' })), b = ((d.inbox && d.inbox.items) || []).map((x) => ({ q: x.idea && x.idea.text, spec: x.idea && x.idea.spec, prio: 1.5, why: 'an idea from the research inbox' }));
  const items = a.concat(b).filter((x) => x.q && x.spec); if (items.length) await call('add', { items }).catch(() => {});
}
/** his own questions also show under 'yours' in the Lab */
function mirror(r) {
  if (r && r.spec && r.result && r.kind !== 'scan') shell.then((s) => { if (!s || !s.get) return; const k = JSON.stringify([r.spec.where, r.spec.outcome, r.spec.by, r.spec.from, r.spec.to]), a = s.get('mine', []).filter((x) => { const c = x.spec || x; return JSON.stringify([c.where, c.outcome, c.by, c.from, c.to]) !== k; }), spec = { ...r.spec, notes: undefined }; s.set('mine', [{ ...spec, spec, result: r.result, at: new Date().toISOString() }, ...a].slice(0, 200)); });
  return r;
}
function go() {
  if (!want || release || document.hidden) return;
  const run = () => new Promise((free) => { release = free; call('start', { every: 60000 / budget().perMinute, max: budget().perVisit, fresh }).then(seed).catch((e) => { st.state = 'waiting'; st.why = e.message; tell({ type: 'state', state: 'waiting', why: e.message }); if (release === free) release = null; free(); }); });
  if (navigator.locks) navigator.locks.request('deepfield-research-loop', { ifAvailable: true }, (l) => { if (l) return run(); st.state = 'waiting'; st.why = 'Another open tab is doing the research.'; tell({ type: 'state', state: 'waiting', why: st.why }); return null; }); else run();
}
function pause() { if (release) { release(); release = null; } if (W) call('stop').catch(() => {}); }
const off = () => !budget().on;
export const research = {
  start(force) { if (force) { budget({ on: true }); fresh = true; } if (off() || want) return; want = true; go(); },
  stop() { want = false; budget({ on: false }); pause(); st.state = 'paused'; st.now = null; tell({ type: 'state', state: 'paused' }); },
  ask: async (text) => mirror(await call('ask', { text, data: await data() })), run: async (spec) => mirror(await call('run', { spec, data: await data() })), add: (items) => call('add', { items }), list: (max) => call('list', { max }), feats: () => call('feats'), reload: () => call('reload'),
  status: () => ({ ...st, wanted: want }),
};
if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => (document.hidden ? pause() : go()));
// Settings changed: on, off or another pace, at once
shell.then((s) => s && s.on && s.on('phone.budget', (b) => { if (!b) return; if (!b.on) { if (want) research.stop(); } else if (!want) research.start(true); else if (release) call('start', { every: 60000 / b.perMinute, max: b.perVisit }).catch(() => {}); }));
export default research;
