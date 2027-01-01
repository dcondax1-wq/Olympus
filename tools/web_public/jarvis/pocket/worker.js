// The JARVIS engine of the Mac (core/, Python + SQLite) inside a web worker, so the page never waits for it. pocket.js talks to it. How fast: node tools/speed/jarvis_speed.cjs
// in:  { id, up: {keys} } | { id, method, path, body } | { keys } | { save: true }      out: { id, r } | { ev: 'up' | 'load' | 'moved', ... }
import { loadPyodide } from './py/pyodide.mjs';
const HERE = new URL('.', import.meta.url).href, V = new URL(import.meta.url).search, HOME = '/home/olympus';
const PACK = { lib: '7fbf60c6', core: '25daf47b4dc9301c', boot: '606af98db0165280' };                                  // written by tools/pocket_build.py: the pack this worker belongs to
self.LINE = { get on() { return navigator.onLine !== false; } };                                                    // boot.py asks before it waits for a site (Python cannot read navigator itself here)
let py = null, busy = false, dirty = false, saving = null, last = 0, hidden = false; const line = [], say = (m) => postMessage(m), net = self.fetch.bind(self), wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const sync = (load) => new Promise((ok, no) => py.FS.syncfs(load, (e) => (e ? no(e) : ok())));
/* ---- two pages open at once share one file of records, and each works on its own copy. So a turn goes: take the lock, take in what the other page wrote, work, write, give the lock back.
 * A page the phone froze while it held the lock is not waited for longer than LONG; when it wakes up it sees that the file moved on, and does its turn again on the new one */
const LONG = 8000, LOCKS = (self.navigator && navigator.locks) || null, CORE = HOME + '/core.db'; let seen = null;
async function locked(f) {
  if (!LOCKS) return f(); const a = new AbortController(), t = setTimeout(() => a.abort(), LONG); let out;
  const go = async () => { clearTimeout(t); out = { v: await f() }; };
  try { await LOCKS.request('olympus-records', { signal: a.signal }, go); } catch (e) { if (out) return out.v; if (!a.signal.aborted) throw e; await LOCKS.request('olympus-records', { steal: true }, go).catch((x) => { if (!out) throw x; }); } finally { clearTimeout(t); } return out.v;
}
/** when the records on the phone were last written (the file system's own list, nothing of it is read) */
const stamp = () => new Promise((ok) => { try { py.FS.filesystems.IDBFS.getDB(HOME, (e, db) => { if (e || !db) return ok(null); try { const q = db.transaction(['FILE_DATA'], 'readonly').objectStore('FILE_DATA').index('timestamp').openKeyCursor(); q.onsuccess = () => { const c = q.result; if (!c) return ok(0); if (c.primaryKey === CORE) return ok(+c.key); c.continue(); }; q.onerror = () => ok(null); } catch (x) { ok(null); } }); } catch (x) { ok(null); } });
/** what the other page wrote comes in -> true when there was something */
async function theirs() {
  const s = await stamp(); if (s === null || s === seen || seen === null) return false; py.runPython("from core import store as _s\nif getattr(_s._local, 'path', None): _s._local.c.close(); _s._local.path = None"); await sync(true); seen = s; dirty = false; return true;
}
async function save() { if (!dirty || !py) return; if (saving) return saving; if (seen !== null) { const s = await stamp(); if (s !== null && s !== seen) return 'moved'; } dirty = false; py.runPython('import boot; boot.tidy()'); saving = sync(false).then(async () => { seen = await stamp(); }).catch((e) => { dirty = true; say({ ev: 'load', text: 'This phone is out of room, so nothing new is kept.', bad: String(e) }); }).finally(() => { saving = null; }); return saving; }

/* ---- what stays on the phone, so that the second start asks the network for nothing
 *   le-pocket-<python>   Python itself (py/), the same cache the site's worker (sw.js) reads and fills
 *   olympus-engine-v1    pack/, wide   the engine's own files   image = the engine as it stands after its start, before anything of his is in it (55 MB, made here, never downloaded):
 *                        the next start wakes up from it in about a second instead of seven          base, made = the same for Python alone, and what it worked out of each file: after an update
 *                        only what changed is worked out again       data/... = the last good copy of the site's data files        try = a start from the picture that never finished */
const CACHES = typeof caches === 'object' ? caches : null, at = (k) => HERE + 'kept/' + k, box = (n) => (CACHES ? CACHES.open(n).catch(() => null) : Promise.resolve(null));
const PY = box('le-pocket-314.0.8'), MINE = box('olympus-engine-v1'), read = async (k) => { try { const c = await MINE, r = c && await c.match(at(k)); return r || null; } catch (e) { return null; } };
const bytes = async (r) => new Uint8Array(await r.arrayBuffer()), put = async (k, b, h) => { try { const c = await MINE; if (!c) return false; await c.put(at(k), new Response(b, { headers: h || {} })); return true; } catch (e) { return false; } }, drop = async (k) => { try { const c = await MINE; if (c) await c.delete(at(k)); } catch (e) { /* nothing there */ } };
const sha = async (b) => { try { return [...new Uint8Array(await crypto.subtle.digest('SHA-256', b))].slice(0, 8).map((x) => x.toString(16).padStart(2, '0')).join(''); } catch (e) { return ''; } };
const gz = async (b, back) => bytes(new Response(new Blob([b]).stream().pipeThrough(back ? new DecompressionStream('gzip') : new CompressionStream('gzip')))), SQUEEZE = typeof CompressionStream === 'function';
const coming = new Map(), puts = [];
/** a file of Python: from the phone, else from the site and then kept. One request however many ask */
async function python(u) {
  const c = await PY; let r = c && await c.match(u, { ignoreSearch: true }).catch(() => null); if (r) return r;
  if (!coming.has(u)) coming.set(u, net(u).then((x) => { if (x.ok && c) puts.push(c.put(u, x.clone()).catch(() => null)); return x; })); r = await coming.get(u); return r.clone();
}
self.fetch = (u, o) => { const s = String((u && u.url) || u); return s.startsWith(HERE + 'py/') ? python(s) : net(u, o); };
/** a file of the pack: kept only when it is the very one this worker was built with */
async function pack(name, id) {
  const k = `pack/${name}?${id}`, hit = await read(k); if (hit) return bytes(hit); const r = await net(HERE + name + V); if (!r.ok) throw new Error(`${name} ${r.status}`); const b = await bytes(r); if (!id || await sha(b) === id) put(k, b); return b;
}
const LOCK = { info: { abi_version: '2026_0', arch: 'wasm32', platform: 'emscripten_5_0_3', python: '3.14.2', version: '314.0.8' }, packages: {} };      // this engine loads no other Python package, so the 119 KB list of them stays on the site
/** a Python: new, or as the picture shows it */
async function python314(image) {
  const o = { indexURL: HERE + 'py/', stdLibURL: `${HERE}py/std-${PACK.lib}.zip`, lockFileContents: LOCK, stdout() {}, stderr() {} }; if (CACHES) o._makeSnapshot = true;
  if (image) { const f = (await import('./py/pyodide.asm.mjs')).default; o._loadSnapshot = image; o.createPyodideModule = async (x) => { const M = await f(x); if (M.HEAP8.length < image.length) M._emscripten_resize_heap(image.length); return M; }; }         // the memory must be as large as the picture before it goes in
  return loadPyodide(o);
}
const zone = () => { const y = new Date().getFullYear(); return `${Intl.DateTimeFormat().resolvedOptions().timeZone}|${new Date(y, 0, 1).getTimezoneOffset()}|${new Date(y, 6, 1).getTimezoneOffset()}`; };
const ID = encodeURIComponent([PACK.lib, PACK.core, PACK.boot, zone()].join('|')), BASE = encodeURIComponent([PACK.lib, zone()].join('|'));

const REST = `import boot; boot.REST.url = ${JSON.stringify(`${HERE}py/rest-${PACK.lib}.zip`)}`;
async function up(keys) {
  const t0 = performance.now(), laps = {}; let t = t0; const lap = (k) => { const n = performance.now(); laps[k] = Math.round(n - t); t = n; }; say({ ev: 'load', part: 0.05 });
  const wide = await read('wide?' + PACK.core), data = fresh(), core = wide ? Promise.resolve(null) : pack('core.zip', PACK.core), boot = pack('boot.py', PACK.boot); core.catch(() => 0); boot.catch(() => 0); python(HERE + 'py/pyodide.asm.wasm').catch(() => 0); python(`${HERE}py/std-${PACK.lib}.zip`).catch(() => 0);
  const files = async (made) => { py.FS.mkdirTree('/olympus'); py.FS.writeFile('/olympus/boot.py', await boot); py.FS.writeFile('/tmp/core.zip', wide ? await bytes(wide) : await core); if (made) py.FS.writeFile('/tmp/made.zip', made); };
  const tries = +((await read('try')) ? await (await read('try')).text() : 0) || 0, tired = tries >= 3; let from = 'new', shot = null, r = tired ? null : await read('image?' + ID);
  if (r) {
    try { await put('try', String(tries + 1)); const b = await bytes(r); lap('picture'); say({ ev: 'load', part: 0.4 }); py = await python314(b); lap('python'); await files(); py.runPython(REST); py.runPython("boot.unpack('/tmp/core.zip'); boot.wake()"); lap('files'); from = 'picture'; }
    catch (e) { py = null; await drop('image?' + ID); laps.bad = String(e).slice(0, 200); }
  }
  if (!py) {
    let b = SQUEEZE && !tired ? await read('base?' + BASE) : null, made = await read('made'); if (b) try { py = await python314(await gz(await bytes(b), true)); from = 'base'; } catch (e) { py = null; drop('base?' + BASE); laps.bad = String(e).slice(0, 200); }
    if (!py) py = await python314(); lap('python'); say({ ev: 'load', part: 0.5 }); await files(made && await bytes(made)); lap('files'); say({ ev: 'load', part: 0.6 });
    py.runPython("import sys; sys.path.insert(0, '/olympus'); import boot"); py.runPython(REST); py.runPython("boot.unpack('/tmp/core.zip', '/tmp/made.zip')"); lap('unpack');
    let base = null; if (from === 'new') { py.runPython('boot.library()'); if (!tired && SQUEEZE) base = picture(); lap('library'); }
    py.runPython(`boot.load(${JSON.stringify(HOME)})`); lap('parts'); if (!tired) shot = { image: picture(), base }; lap('look');
  }
  say({ ev: 'load', part: 0.85 }); let x = null;
  await locked(async () => {
  py.FS.mkdirTree(HOME); try { py.FS.mount(py.FS.filesystems.IDBFS, {}, HOME); await sync(true); seen = await stamp(); } catch (e) { say({ ev: 'load', text: 'This browser keeps nothing between visits (private window).' }); } lap('records');
  await Promise.race([data, wait(250)]); await settle(); lap('data'); if (keys) use(keys);                           // the site's files had the whole start to arrive; late ones go in when they come
  x = JSON.parse(py.runPython(`boot.up(${JSON.stringify(HOME)})`)); lap('up'); dirty = true; await save();
  }); say({ ev: 'up', ...x, ms: Math.round(performance.now() - t0), from, laps: { ...laps, ...(blind ? { blind } : {}) } }); setInterval(clock, 20000); setTimeout(() => keep(shot), 2500); return x;                     // he can ask at once; writing to the phone comes after
}
let blind = ''; function picture() { try { return py.makeMemorySnapshot(); } catch (e) { blind = String(e).slice(0, 300); return null; } }
/** once he can ask: the pictures and the files go to the phone, those of older versions go away */
async function keep(shot) {
  try {
    if (busy) return void setTimeout(() => keep(shot), 1500); coming.clear(); await drop('try'); if (!shot) return void tidy(); if (shot.image) await put('image?' + ID, shot.image); shot.image = null;
    if (shot.base) { const b = await gz(shot.base); shot.base = null; await put('base?' + BASE, b); } if (busy) await wait(1500); py.runPython("boot.kept('/tmp/kept.zip')"); await put('made', py.FS.readFile('/tmp/kept.zip')); py.FS.unlink('/tmp/kept.zip');
    if (!(await read('wide?' + PACK.core))) { py.runPython("boot.loose('/tmp/core.zip', '/tmp/wide.zip')"); if (await put('wide?' + PACK.core, py.FS.readFile('/tmp/wide.zip'))) await drop(`pack/core.zip?${PACK.core}`); py.FS.unlink('/tmp/wide.zip'); } await tidy();
  } catch (e) { /* no room: it only starts slower */ }
}
async function tidy() {
  const c = await MINE, p = await PY, mine = [at('image?' + ID), at('base?' + BASE), at('made'), at('wide?' + PACK.core), at(`pack/boot.py?${PACK.boot}`)]; if (c) for (const k of await c.keys()) if (!mine.includes(k.url) && !k.url.startsWith(at('data/'))) await c.delete(k);
  if (p) for (const k of await p.keys()) if (/\/py\/(?:python_stdlib\.zip|pyodide-lock\.json|(?:std|rest)-\w+\.zip)/.test(k.url) && !k.url.includes(PACK.lib)) await p.delete(k);
  for (const f of ['pyodide.mjs', 'pyodide.asm.mjs', `rest-${PACK.lib}.zip`]) await python(HERE + 'py/' + f).catch(() => 0);                    // one visit is enough: Python's own two scripts and the other half of its library are here too when there is no signal later
  await Promise.all(puts.splice(0)); coming.clear(); say({ ev: 'kept' });
}
function use(keys) { const f = py.globals.get('boot').keys; f(JSON.stringify(keys)); f.destroy(); }
/* the few data files the tools read are the site's own published ones, new every ten minutes. No answer waits for them: the last good copy is there until the new one is */
const LIST = [["tools/web_public/agency/showcase/brand.json", "agency/showcase/brand.json"], ["tools/web_public/board/board.json", "board/board.json"], ["tools/web_public/business/decisions.json", "business/decisions.json"], ["tools/web_public/jarvis/calls/steps.json", "jarvis/calls/steps.json"], ["tools/web_public/nq/data_health.json", "nq/data_health.json"], ["tools/web_public/renaissance/trading_state.json", "renaissance/trading_state.json"], ["tools/web_public/status_feed.json", "status_feed.json"], ["tools/web_public/trading/trades.json", "trading/trades.json"], ["tools/web_public/videos/list.json", "videos/list.json"], ["tools/web_public/videos/videos.json", "videos/videos.json"]];                                                                    // written by tools/pocket_build.py: [where the engine looks, where the site has it]
const news = new Map(); let open = false;
const into = (to, b) => { try { py.FS.mkdirTree('/olympus/' + to.slice(0, to.lastIndexOf('/'))); py.FS.writeFile('/olympus/' + to, b); } catch (e) { /* the copy that was there stays */ } };
async function soon(u, ms) { const a = new AbortController(), t = setTimeout(() => a.abort(), ms); try { const r = await net(u, { signal: a.signal }); if (!r.ok) throw new Error(u); return await bytes(r); } finally { clearTimeout(t); } }
function fresh() {
  last = Date.now(); const p = Promise.all(LIST.map(async ([to, from]) => { try { const b = await soon(new URL('../../' + from, HERE).href, 8000); if (open) into(to, b); else news.set(to, b); put('data/' + to, b); } catch (e) { /* the last good copy stays */ } })).then(() => { p.done = true; }); return p;
}
/** what is here already goes in: the copies of the last visit where nothing newer came yet, then what came */
async function settle() { for (const [to] of LIST) if (!news.has(to)) { const r = await read('data/' + to); if (r && !news.has(to)) into(to, await bytes(r)); } open = true; news.forEach((b, to) => into(to, b)); news.clear(); }

function one(m) { const f = py.globals.get('boot').call, r = JSON.parse(f(m.method || 'GET', m.path, m.body ? JSON.stringify(m.body) : '')); f.destroy(); if (m.method === 'POST') dirty = true; return r; }
const safe = (m) => { try { return one(m); } catch (e) { return { ok: false, say: 'The engine on this phone tripped over that one. Nothing was lost.', bad: String(e).slice(-300) }; } };
/** one thing he said: it is on the phone before he hears that it is, or he hears that it is not */
async function his(m) {
  for (let k = 0; ; k++) { await theirs(); const r = safe(m); if (await save() === 'moved' && k < 3) continue; if (dirty) await save(); if (dirty && r.say) r.say += ' There is no room left on this phone, so this is not saved.'; return r; }
}
let ticks = 0; const step = (c) => { const f = py.globals.get('boot').work, r = f(!!c); f.destroy(); return r; };
const late = () => { if (dirty && py && !busy) locked(save).catch(() => 0); };
let beat = 0; async function clock() { if (busy || (hidden && beat++ % 3)) return; if (!hidden && Date.now() - last > 600000) fresh(); ticks = 1; run(); }           // a page nobody looks at: no files, one look a minute
async function run() {                                                              // his words first, then the missions one step at a time
  if (busy || !py) return; busy = true;
  try {
    for (;;) {
      const m = line.shift();
      if (m && m.method !== 'POST') { await theirs(); say({ id: m.id, r: safe(m) }); }
      else if (m) { say({ id: m.id, r: await locked(() => his(m)) }); ticks = ticks || 2; }
      else if (ticks) { const more = await locked(async () => { await theirs(); const x = step(ticks === 1); dirty = dirty || x; if (await save() === 'moved') await theirs(); return x; }); if (more) say({ ev: 'moved' }); ticks = more ? 2 : 0; } else break;
      await new Promise((ok) => setTimeout(ok, 0));
    }
  } finally { busy = false; } if (dirty) setTimeout(() => { if (!busy) late(); }, 250);
}
let ready = null;
onmessage = async ({ data: m }) => {
  if (m.keys && !m.up) { if (py) use(m.keys); return; } if ('hidden' in m) hidden = m.hidden; if (m.save || 'hidden' in m) return void (hidden || m.save ? late() : 0);
  if (m.up) { try { ready = ready || up(m.up.keys); say({ id: m.id, r: { ok: true, ...(await ready) } }); } catch (e) { ready = null; say({ id: m.id, r: { ok: false, off: true, say: 'The engine did not start on this phone.', bad: String(e).slice(-400) } }); } return; }
  try { await ready; } catch (e) { /* told already */ } line.push(m); run();
};
