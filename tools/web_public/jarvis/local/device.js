// THE BRAIN HE KEEPS ON THIS DEVICE: switched on with one tap, kept in the browser's own storage, gone with one tap. The worker (worker.js) does the work; this file decides if, when and how long it lives.
//   createDeviceBrain({ nav, keep, files, makeWorker, tell, now, hidden }) -> { state, model, p, mb, why, offers(), look(), turnOn(id), stop(), turnOff(), remove(id), ask(), warm(), rest() }
//   state   'none' this machine cannot | 'off' not here, or switched off | 'loading' it comes | 'ready' it answers (and wakes up first when it slept) | 'failed' his next tap decides
// THE RULES  1. nothing is fetched without his tap: a later visit wakes the brain with every door shut, and when the browser threw the files away it says so and waits.
//            2. a page that was killed while it loaded never tries again by itself (the mark `try` is still there, and the page never said goodbye).
//            3. it sleeps after a while, on a phone also when the app is not in front: a phone closes the page that holds the most memory.
//            4. one tab at a time holds it.
import { MODELS, byId, chip, machine, offers, size } from './models.js?v=1';
const KEY = 'jarvis.local', BOXES = ['webllm/model', 'webllm/config', 'webllm/wasm'];
const WHY = { net: 'The line broke. What already came is kept: tap again and it goes on.', memory: 'This device ran out of graphics memory. Take the smaller one.', space: 'There is not enough free space for it.', chip: 'This graphics chip cannot run it.', gone: 'The browser threw its files away. It needs the download again.', slow: 'It took too long to wake up, so I stopped it.', other: 'It did not start. Nothing else is broken; try once more, or take the smaller one.',
  killed: 'This page was closed while the brain was loading, most likely for lack of memory. It stays off until you tap it.', elsewhere: 'Another JARVIS tab on this device holds the brain right now.' };

export function createDeviceBrain({ nav = {}, keep, files, makeWorker, tell = () => {}, now = Date.now, page = null, napAfter } = {}) {
  const kind = machine(nav), hand = /^(iphone|ipad|android)$/.test(kind), nap = napAfter || (hand ? 180000 : 900000);
  let S = {}, state = 'off', why = '', p = 0, phase = '', w = null, awake = false, waking = null, turn = 0, job = null, napT = 0, free = null, mine = 0;
  const read = () => { try { S = JSON.parse(keep.getItem(KEY) || '{}') || {}; } catch (e) { S = {}; } return S; }, write = () => { try { keep.setItem(KEY, JSON.stringify(S)); } catch (e) { /* this visit only */ } };
  const set = (s, x = {}) => { state = s; if ('why' in x) why = x.why; if ('p' in x) p = x.p; if ('phase' in x) phase = x.phase; tell(); };
  const box = async (name) => { try { return files ? await files.open(name) : null; } catch (e) { return null; } };
  const count = async (m) => { const c = await box(BOXES[0]); if (!c) return 0; try { return (await c.keys()).filter((r) => r.url.startsWith(m.rec.model)).length; } catch (e) { return 0; } };
  const has = async (m) => { const g = (S.got || {})[m.id]; return !!g && (await count(m)) >= g; };
  /** the worker ends: all its memory is free at once, whatever it was doing */
  function end() { clearTimeout(napT); if (w) { try { w.onmessage = w.onerror = null; w.terminate(); } catch (e) { /* gone */ } } w = null; awake = false; waking = null; if (free) { free(); free = null; } if (job) { const j = job; job = null; j.no(Object.assign(new Error('ended'), { kind: 'ended' })); } }
  const sleepy = () => { clearTimeout(napT); napT = setTimeout(() => { if (!job) end(); tell(); }, nap); if (napT && napT.unref) napT.unref(); };
  /** one tab at a time: two of them would take the memory twice. Without the lock API it is simply tried */
  const lock = () => new Promise((ok) => { const L = nav.locks; if (!L || !L.request) { ok(true); return; } L.request('jarvis-brain', { ifAvailable: true }, (l) => { if (!l) { ok(false); return undefined; } return new Promise((bye) => { free = bye; ok(true); }); }).catch(() => ok(true)); });

  /** read what was, when the page opens: no worker, no download, no GPU */
  async function look() {
    read(); const m = byId(S.id);
    if (S.try) { const left = S.try.left; S.try = null; if (!left) { S.on = false; S.killed = (S.killed || 0) + 1; write(); set('failed', { why: WHY.killed }); return state; } write(); }
    if (S.on && m) { if (await has(m)) set('ready', { why: '' }); else { S.on = false; if (S.got) delete S.got[m.id]; write(); set('failed', { why: WHY.gone }); } return state; }
    set('off', { why: '' }); const no = await chip(nav); if (no) set('none', { why: no }); return state;
  }
  function wake(m, mayFetch) {
    if (awake && w) return Promise.resolve(true); if (waking) return waking; const me = ++mine;
    waking = (async () => {
      if (!(await lock())) throw Object.assign(new Error('elsewhere'), { kind: 'elsewhere' }); if (me !== mine) { end(); throw Object.assign(new Error('stopped'), { kind: 'stopped' }); }
      S.try = { at: now(), id: m.id }; write();          // the mark: it goes when this ends in any way a living page can see
      return new Promise((ok, no) => {
        let still = 0; const fail = (k) => { clearTimeout(still); S.try = null; write(); end(); no(Object.assign(new Error(k), { kind: k })); }, move = () => { clearTimeout(still); still = setTimeout(fail, mayFetch ? 240000 : 90000, mayFetch ? 'net' : 'slow'); if (still && still.unref) still.unref(); };
        quit = () => { clearTimeout(still); no(Object.assign(new Error('stopped'), { kind: 'stopped' })); };
        try { w = makeWorker(); } catch (e) { fail('other'); return; } move(); w.onerror = () => fail('other');
        w.onmessage = (e) => { const d = e.data || {}; if (d.t === 'progress') { move(); set(state, { p: d.phase === phase ? Math.max(p, d.p) : d.p, phase: d.phase }); } else if (d.t === 'ready') { clearTimeout(still); S.try = null; write(); awake = true; quit = null; w.onmessage = heard; w.onerror = () => { end(); set('failed', { why: WHY.other }); }; sleepy(); ok(true); } else if (d.t === 'error') fail(d.kind || 'other'); };
        w.postMessage({ t: 'load', rec: m.rec, mayFetch: !!mayFetch, mb: m.mb });
      });
    })().finally(() => { waking = null; });
    return waking;
  }
  let quit = null;
  const heard = (e) => { const d = e.data || {}; if (!job || d.n !== job.n) return; if (d.t === 'words') job.words(d.d); else if (d.t === 'done') { const j = job; job = null; sleepy(); j.ok(d.why); } else if (d.t === 'error') { const j = job; job = null; if (/memory|gone/.test(d.kind)) { end(); } else sleepy(); j.no(Object.assign(new Error(d.kind), { kind: d.kind })); } };

  /** HIS TAP: check first, then fetch, then wake. Never throws: the state and `why` say how it ended */
  async function turnOn(id) {
    const m = byId(id) || byId(S.id) || offers(nav).find((x) => x.best); if (!m || !offers(nav).some((x) => x.id === m.id)) { set('failed', { why: WHY.memory }); return false; } if (state === 'loading') return false;
    read(); end(); set('loading', { p: 0, phase: 'start', why: '' }); S.id = m.id; const me = mine;
    const no = await chip(nav); if (no) { set('none', { why: no }); return false; }
    const have = await has(m); if (me !== mine) return false;
    if (!have && nav.storage && nav.storage.estimate) { const e = await nav.storage.estimate().catch(() => null), left = e && e.quota ? (e.quota - (e.usage || 0)) / 1e6 : Infinity; if (left < m.mb * 1.1) { set('failed', { why: `It needs ${size(m.mb)} of free space and this browser has ${size(Math.max(0, left))} left for this site.` }); return false; } }
    if (nav.storage && nav.storage.persist) nav.storage.persist().catch(() => {});          // so the browser does not throw it away when space gets short
    let lit = null; if (nav.wakeLock) nav.wakeLock.request('screen').then((l) => { lit = l; if (state !== 'loading') l.release(); }).catch(() => {});          // a phone that goes dark drops the line
    try { await wake(m, true); const n = await count(m); S.on = true; S.killed = 0; S.got = { ...(S.got || {}), [m.id]: n || 1 }; write(); set('ready', { p: 1, why: '' }); return true; }
    catch (e) { if (e && e.kind === 'stopped') { set('off', { why: '' }); return false; } set('failed', { why: WHY[e && e.kind] || WHY.other }); return false; } finally { if (lit) lit.release().catch(() => {}); }
  }
  /** he changed his mind while it comes: what already arrived stays for the next time */
  function stop() { if (state !== 'loading') return; mine++; S.try = null; write(); const q = quit; quit = null; end(); if (q) q(); set('off', { why: '' }); }
  function turnOff() { mine++; end(); S.on = false; S.try = null; write(); set('off', { why: '' }); }
  /** away for good: the files too. Done from here, so it works even when the brain itself does not start */
  async function remove(id) {
    turnOff(); let n = 0; const L = id ? [byId(id)] : MODELS;
    for (const name of BOXES) { const c = await box(name); if (c) for (const r of await c.keys().catch(() => [])) if (L.some((m) => m && (r.url.startsWith(m.rec.model) || r.url === m.rec.model_lib))) { if (await c.delete(r).catch(() => false)) n++; } }
    for (const m of L) if (m && S.got) delete S.got[m.id]; S.killed = 0; write(); set('off', { why: '', p: 0 }); return n;
  }
  const model = () => byId(S.id);
  async function warm() { if (state !== 'ready' || !model()) return false; try { await wake(model(), false); return true; } catch (e) { const k = e && e.kind; if (k === 'elsewhere' || k === 'stopped') return false; S.on = false; if (k === 'gone' && S.got) delete S.got[S.id]; write(); set('failed', { why: WHY[k] || WHY.other }); return false; } }
  /** one question at a time: a new one ends the one before it */
  async function ask(messages, { onWords = () => {}, signal, max, warmth } = {}) {
    if (signal && signal.aborted) return { text: '', why: 'stopped' }; if (job) { job.cut(); } if (!(await warm())) throw Object.assign(new Error('not awake'), { kind: 'gone' }); if (signal && signal.aborted) return { text: '', why: 'stopped' };
    clearTimeout(napT); const n = ++turn; let text = '', over = '';
    return new Promise((ok, no) => {
      const halt = (y) => { if (over) return; over = y; try { w.postMessage({ t: 'stop' }); } catch (e) { /* gone */ } if (signal) signal.removeEventListener('abort', bye); if (job && job.n === n) job = null; sleepy(); ok({ text, why: y }); }, bye = () => halt('stopped'); if (signal) signal.addEventListener('abort', bye, { once: true });
      if (job) job.cut(); job = { n, cut: bye, words: (d) => { text += d; if (!over && onWords(text) === false) halt('enough'); }, ok: (y) => { if (signal) signal.removeEventListener('abort', bye); if (!over) ok({ text, why: y }); }, no: (e) => { if (signal) signal.removeEventListener('abort', bye); if (!over) no(e); } };
      w.postMessage({ t: 'ask', n, messages, max, warmth });
    });
  }
  if (page) {
    page.addEventListener('pagehide', () => { if (waking && S.try) { S.try.left = 1; write(); } });          // he left while it loaded: that is no crash
    page.addEventListener('pageshow', (e) => { if (e.persisted && S.try) { delete S.try.left; write(); } });
    const d = page.document; let t = 0; if (hand && d) d.addEventListener('visibilitychange', () => { clearTimeout(t); if (d.visibilityState === 'hidden' && state !== 'loading') t = setTimeout(() => { end(); tell(); }, 15000); });
  }
  return { look, turnOn, stop, turnOff, remove, warm, ask, rest: end, offers: () => offers(nav), has: (id) => has(byId(id)), kind, get state() { return state; }, get why() { return why; }, get p() { return p; }, get phase() { return phase; }, get awake() { return awake; }, get model() { return model(); }, get mb() { return model() ? model().mb : 0; }, get kept() { return Object.keys(S.got || {}); } };
}
