// ATLAS Research: the worker. Loads the session table, runs the research loop and his questions off the screen's thread.
// in  { cmd: 'start' | 'stop' | 'ask' | 'run' | 'list' | 'queue' | 'add' | 'reload', n, ... }   out { n, ok, r } for a request, { type } for news of the loop
import { createLoop } from './loop.js?v=1';
import { prepare } from './analyst.js?v=1';
import { open } from './mem.js?v=1';
import { merge } from './import.js?v=1';

let L = null, on = false, busy = false, timer = 0, every = 3000, T = null;
const post = (m) => self.postMessage(m), base = new URL('../data/', import.meta.url);
const get = async (f) => { const r = await fetch(new URL(f, base), { cache: 'no-cache' }); if (!r.ok) throw new Error(`${f} is not there yet`); return r.json(); };
async function load() {
  const mem = await open(), [s, f] = await Promise.all([get('sessions.json'), get('features.json').catch(() => null)]);
  T = prepare(merge(s, await mem.all('bars')), f); L = createLoop({ T, mem, post }); await L.ready; return L;
}
let R = null; const ready = () => R || (R = load().catch((e) => { R = null; throw e; }));
async function tick() {
  timer = 0; if (!on || busy) return; busy = true; let e = null;
  try { await ready(); e = await L.step(); } catch (x) { on = false; post({ type: 'state', state: 'waiting', why: String(x.message || x) }); }
  busy = false;
  if (on && !e) { on = false; post({ type: 'state', state: 'rested', why: 'This visit\'s tests are used up.', s: L.state() }); }
  if (on && !timer) timer = setTimeout(tick, every);
}
self.onmessage = async (ev) => {
  const m = ev.data || {};
  try {
    let r = null;
    if (m.cmd === 'start') { await ready(); if (m.every) every = Math.max(300, m.every); if (m.max) L.budget(m.max, m.fresh); on = true; post({ type: 'state', state: 'running', s: L.state() }); if (!timer) timer = setTimeout(tick, 50); r = L.state(); }
    else if (m.cmd === 'stop') { on = false; if (timer) { clearTimeout(timer); timer = 0; } r = L ? L.state() : null; post({ type: 'state', state: 'paused', s: r }); }
    else if (m.cmd === 'reload') { const was = on; on = false; R = null; await ready(); on = was; if (on && !timer) timer = setTimeout(tick, 50); r = { rows: T.rows.length, last: T.last }; }
    else { await ready();
      if (m.cmd === 'ask') r = await L.ask(m.text, m.data); else if (m.cmd === 'run') r = await L.runSpec(m.spec, m.data); else if (m.cmd === 'add') r = await L.add(m.items);
      else if (m.cmd === 'list') r = { exps: L.exps().slice().sort((a, b) => b.at - a.at).slice(0, m.max || 100), queue: L.queue().slice(0, 50), state: L.state(), table: { rows: T.rows.length, first: T.rows[0][0], last: T.last, at: T.at, cols: T.cols.length } };
      else if (m.cmd === 'feats') r = { cols: T.cols, feats: T.feats }; }
    post({ n: m.n, ok: true, r });
  } catch (e) { post({ n: m.n, ok: false, why: String((e && e.message) || e) }); }
};
