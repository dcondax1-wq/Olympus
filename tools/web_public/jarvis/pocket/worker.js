// The JARVIS engine of the Mac (core/, Python + SQLite) inside a web worker, so the page never waits for it. pocket.js talks to it.
// in:  { id, up: {keys} } | { id, method, path, body } | { keys } | { save: true }      out: { id, r } | { ev: 'up' | 'load' | 'moved', ... }
import { loadPyodide } from './py/pyodide.mjs';
const HERE = new URL('.', import.meta.url).href, V = new URL(import.meta.url).search, HOME = '/home/olympus';
let py = null, busy = false, dirty = false, saving = null, last = 0; const line = [], say = (m) => postMessage(m);
const get = async (u, kind) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u} ${r.status}`); return r[kind](); };
const sync = (load) => new Promise((ok, no) => py.FS.syncfs(load, (e) => (e ? no(e) : ok())));
async function save() { if (!dirty || !py) return; if (saving) return saving; dirty = false; py.runPython('import boot; boot.tidy()'); saving = sync(false).catch((e) => { dirty = true; say({ ev: 'load', text: 'This phone is out of room, so nothing new is kept.', bad: String(e) }); }).finally(() => { saving = null; }); return saving; }

async function up(keys) {
  const t0 = performance.now(); say({ ev: 'load', part: 0.05 });
  const [p, zip, boot] = await Promise.all([loadPyodide({ indexURL: HERE + 'py/', stdout() {}, stderr() {} }), get(HERE + 'core.zip' + V, 'arrayBuffer'), get(HERE + 'boot.py' + V, 'text')]); py = p; say({ ev: 'load', part: 0.7 });
  py.unpackArchive(new Uint8Array(zip), 'zip', { extractDir: '/olympus' }); py.FS.writeFile('/olympus/boot.py', boot);
  py.FS.mkdirTree(HOME); try { py.FS.mount(py.FS.filesystems.IDBFS, {}, HOME); await sync(true); } catch (e) { say({ ev: 'load', text: 'This browser keeps nothing between visits (private window).' }); }
  await fresh(); py.runPython("import sys; sys.path.insert(0, '/olympus'); import boot"); if (keys) use(keys);
  const r = JSON.parse(py.runPython(`boot.up(${JSON.stringify(HOME)})`)); dirty = true; say({ ev: 'up', ...r, ms: Math.round(performance.now() - t0) }); setInterval(clock, 20000); setTimeout(save, 400); return r;                     // he can ask at once; writing to the phone comes after
}
function use(keys) { const f = py.globals.get('boot').keys; f(JSON.stringify(keys)); f.destroy(); }
// the few data files the tools read are the site's own published ones, new every ten minutes
async function fresh() { let L = []; try { L = await get(HERE + 'files.json' + V, 'json'); } catch (e) { return; } last = Date.now(); await Promise.all(L.map(async ([to, from]) => { try { const b = new Uint8Array(await get(new URL('../../' + from, HERE).href, 'arrayBuffer')); py.FS.mkdirTree('/olympus/' + to.slice(0, to.lastIndexOf('/'))); py.FS.writeFile('/olympus/' + to, b); } catch (e) { /* the copy of the day the engine was packed */ } })); }

function one(m) { const f = py.globals.get('boot').call, r = JSON.parse(f(m.method || 'GET', m.path, m.body ? JSON.stringify(m.body) : '')); f.destroy(); if (m.method === 'POST') dirty = true; return r; }
let ticks = 0; const step = (c) => { const f = py.globals.get('boot').work, r = f(!!c); f.destroy(); return r; };
async function clock() { if (busy) return; if (Date.now() - last > 600000) await fresh(); ticks = 1; run(); }
async function run() {                                                              // his words first, then the missions one step at a time
  if (busy || !py) return; busy = true;
  try {
    for (;;) {
      const m = line.shift();
      if (m) { let r; try { r = one(m); } catch (e) { r = { ok: false, say: 'The engine on this phone tripped over that one. Nothing was lost.', bad: String(e).slice(-300) }; } say({ id: m.id, r }); ticks = ticks || 2; } else if (ticks) { const more = step(ticks === 1); dirty = dirty || more; if (more) say({ ev: 'moved' }); ticks = more ? 2 : 0; } else break;
      await new Promise((ok) => setTimeout(ok, 0));
    }
  } finally { busy = false; } setTimeout(() => { if (!busy) save(); }, 250);
}
let ready = null;
onmessage = async ({ data: m }) => {
  if (m.keys && !m.up) { if (py) use(m.keys); return; } if (m.save) return void save();
  if (m.up) { try { ready = ready || up(m.up.keys); say({ id: m.id, r: { ok: true, ...(await ready) } }); } catch (e) { ready = null; say({ id: m.id, r: { ok: false, off: true, say: 'The engine did not start on this phone.', bad: String(e).slice(-400) } }); } return; }
  try { await ready; } catch (e) { /* told already */ } line.push(m); run();
};
