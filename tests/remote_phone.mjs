// the phone's side of tests/test_core_remote.py: renaissance/os/remote.js against a pretend GitHub. node remote_phone.mjs <address> <what> <json>
import { readFileSync } from 'node:fs';
const [, , api, what, arg] = process.argv, a = JSON.parse(arg || '{}'), m = await import('data:text/javascript;base64,' + readFileSync(new URL('../tools/web_public/renaissance/os/remote.js', import.meta.url)).toString('base64'));
const S = a.store || {}, ls = { getItem: (k) => S[k] ?? null, setItem: (k, v) => { S[k] = String(v); }, removeItem: (k) => { delete S[k]; } }; S['jarvis.vault'] = S['jarvis.vault'] || JSON.stringify({ repo: 'me/notes', token: 'key' });
let off = a.clock || 0, dead = !!a.offline; const r = m.make({ api, ls, pace: 0.05, clock: () => Date.now() / 1000 + off, get: (...x) => (dead ? Promise.reject(new TypeError('no signal')) : fetch(...x)) }), wait = (ms) => new Promise((ok) => setTimeout(ok, ms)), until = async (f, ms = 12000) => { const t = Date.now(); while (!f() && Date.now() - t < ms) await wait(20); return f(); }, over = (x) => ['done', 'failed', 'expired'].includes(x.state);
const out = {};
if (a.code) out.pair = await r.pair(a.code);
if (what === 'say') { const x = r.send(a.text); await until(() => over(x)); out.item = x; }
if (what === 'os') { const OS = await r.remote(a.ms || 160000); out.os = !!OS; if (OS) { out.say = await OS.say(a.text); out.get = await OS.get('find?kind=task'); } }
if (what === 'ask') { const x = r.send(a.text); await until(() => over(x)); const y = r.answer(x.out.approval, a.yes); await until(() => over(y)); out.item = x; out.then = y; }
if (what === 'asleep') { const t = Date.now(); out.os = !!(await r.remote(a.ms || 4000)); out.ms = Date.now() - t; out.items = r.state().items.length; }
if (what === 'line') { const x = r.send(a.text), y = r.send(a.later); await wait(300); out.first = [x.state, y.state]; off += 660; if (a.drop) r.drop(); dead = false; await r.flush(); await until(() => over(y)); out.items = [x, y]; }
if (what === 'sync') {
  const P = a.phone, here = { phone: true, get: async (p) => (await fetch(`${api}/phone/${p}`)).json(), post: async (p, b) => (await fetch(`${api}/phone/${p}`, { method: 'POST', body: JSON.stringify(b) })).json() }; out.sync = await r.sync(here); out.again = await r.sync(here); }
out.state = r.state(); out.store = S; console.log(JSON.stringify(out)); process.exit(0);
