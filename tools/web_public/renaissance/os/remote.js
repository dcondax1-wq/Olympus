// The phone as the remote control of his Mac, and the two kept in step. The phone cannot reach the Mac, so a command goes as a small sealed file into his own private notes repository
// on GitHub (a branch of its own; the key is the one this phone already keeps for Obsidian, 'jarvis.vault'); the Mac looks there every few seconds, does it, and writes the answer back
// (core/remote.py). Sealed = hidden and signed with a key only this phone and the Mac have, made once from the code on the Mac's screen. Nothing happens before that.
//
//   remote()            -> Promise<OS | null>   the Mac: { mac: true, get(path), post(path, body), run(tool, args), say(text) }, the same answers as on the Mac's own page. null = no Mac paired,
//                                               or it did not answer in 20 seconds (it sleeps, or there is no internet)
//   sync(phoneOS)       -> Promise<{ took, gave } | null>      tasks, notes, contacts ... the same on both (core/sync.py)
//   send(text, { keep })-> item      a sentence for the Mac: waits in line without a signal, dropped after 10 minutes. "... when the Mac is on" (or keep: true) waits up to 7 days
//   hand(tool, args, text) -> item      one tool call for the Mac, waits up to 7 days (the jobs use it)
//   pair(code)          -> Promise<{ ok, say }>       unpair()       state() -> { paired, mac, vault, items }       on(fn) -> stop        fn hears every change
//   item = { n, text, state: 'waiting' | 'sent' | 'working' | 'done' | 'expired' | 'failed', at, end, out, live }      live = the mission as docs/os/CONTRACT.md "Live view" says
const API = 'https://api.github.com', BRANCH = 'olympus-remote', LIFE = 600, KEEP = 7 * 86400, ROUNDS = 300000, CFG = 'jarvis.vault', ME = 'olympus.remote', LINE = 'olympus.remote.q', OPEN = ['waiting', 'sent', 'working'];
const enc = new TextEncoder(), dec = new TextDecoder();
export const b64 = (u) => { let s = ''; for (let i = 0; i < u.length; i += 8192) s += String.fromCharCode(...u.subarray(i, i + 8192)); return btoa(s); }, un64 = (s) => Uint8Array.from(atob(String(s).replace(/\s/g, '')), (c) => c.charCodeAt(0));
const cat = (...L) => { const o = new Uint8Array(L.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of L) { o.set(x, i); i += x.length; } return o; }, rnd = (n) => crypto.getRandomValues(new Uint8Array(n));
const hkey = (k, hash) => crypto.subtle.importKey('raw', k, { name: 'HMAC', hash }, false, ['sign']), mac = async (k, d) => new Uint8Array(await crypto.subtle.sign('HMAC', k, d));

// ---- the seal, the same as core/remote.py: HMAC-SHA512 as the stream, HMAC-SHA256 over everything
const sub = async (key, way, use) => mac(await hkey(key, 'SHA-256'), enc.encode(`olympus ${use} ${way}`));
async function stream(key, nonce, data) {
  const k = await hkey(key, 'SHA-512'), out = new Uint8Array(data.length), n = Math.ceil(data.length / 64);
  for (let a = 0; a < n; a += 256) { const B = await Promise.all(Array.from({ length: Math.min(256, n - a) }, (_, j) => mac(k, cat(nonce, new Uint8Array([(a + j) >>> 24, (a + j) >>> 16, (a + j) >>> 8, a + j]))))); B.forEach((b, j) => { const o = (a + j) * 64; for (let i = 0; i < 64 && o + i < data.length; i++) out[o + i] = data[o + i] ^ b[i]; }); }
  return out;
}
const signed = async (key, way, who, n, t, nonce, c) => mac(await hkey(await sub(key, way, 'sign'), 'SHA-256'), cat(enc.encode(`1|${who}|${n}|${t}|`), nonce, c));
export async function seal(key, way, who, n, obj, t) { const nonce = rnd(16), c = await stream(await sub(key, way, 'hide'), nonce, enc.encode(JSON.stringify(obj))); t = Math.floor(t); return { v: 1, who, n, t, nonce: b64(nonce), c: b64(c), s: b64(await signed(key, way, who, n, t, nonce, c)) }; }
export async function unseal(key, way, who, b) {
  try { const nonce = un64(b.nonce), c = un64(b.c), s = un64(b.s), good = await signed(key, way, who, b.n, b.t, nonce, c); let d = s.length ^ good.length; for (let i = 0; i < good.length; i++) d |= good[i] ^ s[i]; return b.v === 1 && b.who === who && !d ? JSON.parse(dec.decode(await stream(await sub(key, way, 'hide'), nonce, c))) : null; } catch (e) { return null; }
}

// ---- one phone. make({ ... }) is there for the tests: a stand-in for GitHub, a clock, a store
export function make({ api = API, get: fetch_ = (...a) => fetch(...a), ls = localStorage, clock = () => Date.now() / 1000, pace = 1 } = {}) {
  const read = (k, or) => { try { const v = JSON.parse(ls.getItem(k)); return v == null ? or : v; } catch (e) { return or; } }, put = (k, v) => { try { if (v == null) ls.removeItem(k); else ls.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const vault = () => { const c = read(CFG, null); return c && /^[\w.-]+\/[\w.-]+$/.test(c.repo || '') && c.token ? c : null; }, me = () => read(ME, null), mine = (d) => put(ME, { ...(me() || {}), ...d }), now = () => clock() + ((me() || {}).off || 0);
  let items = read(LINE, []), tag = null, sha = null, told = 0, timer = 0, sending = null, again = false, looking = null, lastSent = 0; const ears = new Set(), waits = new Map(), wait = (ms) => new Promise((r) => setTimeout(r, ms * pace));
  const slim = (x) => ({ ...x, out: x.quiet ? undefined : x.out }), save = () => { items = items.filter((x) => !(x.quiet && !OPEN.includes(x.state))).slice(-40); if (!put(LINE, items.map(slim))) put(LINE, items.slice(-8).map((x) => ({ ...slim(x), live: undefined }))); ears.forEach((f) => { try { f(); } catch (e) { /* one ear */ } }); };
  async function gh(method, path, body, raw, etag) {
    const c = vault(); if (!c) throw new Error('no vault'); const r = await fetch_(`${api}/repos/${c.repo}${path}`, { method, cache: 'no-store', headers: { Authorization: 'Bearer ' + c.token, Accept: raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', ...(body ? { 'Content-Type': 'application/json' } : {}), ...(etag ? { 'If-None-Match': etag } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
    let d = null; if (r.status !== 304) { try { d = await r.json(); } catch (e) { /* no answer inside */ } } return { status: r.status, d, etag: r.headers.get('etag') };
  }
  // our own file. GitHub's time comes back with it, so a wrong clock on the phone does not matter
  async function write(obj, who = me().id) {
    const p = `/contents/phone/${who}.json`;
    for (let i = 0; i < 4; i++) {
      const r = await gh('PUT', p, { message: 'Olympus', branch: BRANCH, content: b64(enc.encode(JSON.stringify(obj))), ...(sha ? { sha } : {}) });
      if (r.status === 200 || r.status === 201) { sha = r.d.content.sha; const t = Date.parse((((r.d || {}).commit || {}).committer || {}).date) / 1000, off = t ? t - clock() : 0; return { ok: true, off: Math.abs(off) < 20 ? 0 : off }; }
      if (r.status !== 409 && r.status !== 422) return { ok: false, status: r.status }; const g = await gh('GET', `${p}?ref=${BRANCH}`); sha = g.status === 200 ? g.d.sha : null; await wait(300);
    } return { ok: false, status: 409 };
  }
  const drop = () => { let k = 0; for (const x of items) if (OPEN.includes(x.state) && x.state !== 'working' && now() > x.end) { x.state = 'expired'; x.out = { ok: false, off: true, say: 'Your Mac did not answer in time, so I dropped it. Say it again when the Mac is on.' }; done(x); k++; } if (k) save(); };
  const done = (x) => { const w = waits.get(x.n); if (w) { waits.delete(x.n); w(x.out); } };
  function flush() {                                                      // the line of open commands, sealed again as one letter. Two at once would step on each other: the second goes after the first
    if (sending) { again = true; return sending; }
    return (sending = (async () => {
      try {
        do {
          again = false; drop(); const m = me(), L = items.filter((x) => x.state === 'waiting' || x.state === 'sent'); if (!m || !m.key || !vault() || !L.length) break;
          const seq = (m.seq || 0) + 1; mine({ seq }); const r = await write(await seal(un64(m.key), 'p', m.id, seq, { cmds: L.map(({ n, at, keep, method, path, body }) => ({ n, at, ...(keep ? { keep } : {}), method, path, ...(body ? { body } : {}) })) }, now())); if (!r.ok) { fault = r.status === 401 ? 'GitHub did not take the key of this phone. Connect Obsidian once more.' : ''; break; } fault = ''; lastSent = clock();
          if (Math.abs(r.off - (m.off || 0)) > 60) { const d = r.off - (m.off || 0); mine({ off: r.off }); for (const x of L) if (!x.moved) { x.at += d; x.end += d; x.moved = 1; x.n = next(); swap(x); again = true; } }          // this phone's clock was wrong: the same commands again with the right time
          for (const x of L) if (x.state === 'waiting') x.state = 'sent'; save();
        } while (again);
      } catch (e) { /* no signal: they stay in the line */ } finally { sending = null; } look();
    })());
  }
  let fault = ''; const next = () => { const n = ((me() || {}).n || 0) + 1; mine({ n }); return n; }, moved = new Map(), swap = (x) => { for (const [k, w] of waits) if (w.item === x) { waits.delete(k); waits.set(x.n, w); } };
  async function poll() {
    const m = me(); if (!m || !m.key || !vault()) return; const r = await gh('GET', `/contents/mac/${m.id}.json?ref=${BRANCH}`, null, true, tag); if (r.status !== 200 || !r.d || !r.d.box) return; tag = r.etag;
    const d = await unseal(un64(m.key), 'm', m.id, r.d.box); if (!d || r.d.box.n <= (me().seen || 0)) return; mine({ seen: r.d.box.n, heard: clock() }); told = clock(); let off = null; if (d.bye) { unpair(); fault = 'Your Mac no longer takes commands from this phone. Pair it again on the Mac.'; save(); return; }
    for (const a of d.answers || []) {
      const x = items.find((y) => y.n === a.n); if (!x) continue; if (a.live) x.live = a.live; if (!OPEN.includes(x.state)) continue;
      if (a.state === 'clock' || a.state === 'late' && !x.moved && clock() - x.put < LIFE) { off = d.now - clock(); x.moved = 1; x.at = d.now; x.end = d.now + (x.keep ? KEEP : LIFE); x.n = next(); swap(x); x.state = 'waiting'; continue; }
      if (a.state === 'working') { x.state = 'working'; continue; } x.state = a.state === 'late' ? 'expired' : (a.out || {}).ok === false ? 'failed' : 'done'; x.out = a.out; done(x);
    } if (off != null) { mine({ off }); setTimeout(flush, 0); } save();
  }
  const live = () => items.some((x) => OPEN.includes(x.state) || x.live && ['queued', 'running', 'waiting'].includes(x.live.status) && clock() - x.put < 3600);
  function look() {                                                       // every 2 seconds while an answer is due, slower the longer it takes, not at all when nothing is open or the page is hidden
    if (looking) return looking; return (looking = (async () => {
      try { while (live()) { if (typeof document !== 'undefined' && document.hidden) break; const age = clock() - lastSent; await wait(age < 60 ? 2000 : age < 300 ? 5000 : 20000); try { await poll(); drop(); if (!fault && items.some((x) => x.state === 'waiting')) await (sending || Promise.resolve(setTimeout(flush, 0))); } catch (e) { /* no signal */ } } } finally { looking = null; }
    })());
  }
  function add(method, path, body, o = {}) { const x = { n: next(), put: clock(), at: now(), keep: !!o.keep, end: now() + (o.keep ? KEEP : LIFE), method, path, body, text: o.text || '', quiet: !!o.quiet, state: 'waiting' }; items.push(x); save(); flush(); return x; }
  function ask(method, path, body, ms = 90000) {                          // one question with its answer; a late one is still done and stays in the line
    if (!me() || !me().key) return Promise.resolve({ ok: false, off: true, say: 'No Mac is paired with this phone yet.' }); const x = add(method, path, body, { quiet: true });
    return new Promise((ok) => { let t; const w = (r) => { clearTimeout(t); ok(r); }; w.item = x; waits.set(x.n, w); t = setTimeout(() => { waits.delete(x.n); ok({ ok: false, off: true, say: 'Your Mac has not answered yet. If it wakes up in the next ten minutes, it is still done.', n: x.n }); }, ms * pace); });
  }
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }, ago = (t) => { const s = Math.max(0, clock() - t); return s < 60 ? 'now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : new Date(t * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); };
  const OS = { mac: true, agent: 'jarvis', get: (path) => ask('GET', path), post: (path, body) => ask('POST', path, { agent: 'jarvis', ...body }), run: (tool, args) => OS.post('run', { tool, args: args || {} }), say: (text) => OS.post('say', { text }), el, ago };
  async function remote(ms = 20000) {
    if (!me() || !me().key || !vault()) return null; if (told && clock() - told < 45) return OS; const r = await ask('GET', 'status', null, ms); if (r && r.off) { items = items.filter((x) => x.path !== 'status' || !OPEN.includes(x.state)); save(); return null; } told = clock(); return OS;
  }
  async function pair(code) {
    const c = vault(); if (!c) return { ok: false, say: 'Connect this phone to your notes first, then it can reach the Mac.' }; const clean = String(code).toUpperCase().replace(/[^A-Z0-9]/g, ''); if (clean.length !== 12) return { ok: false, say: 'The code has 12 letters and numbers. It is on your Mac.' };
    try {
      const k = await crypto.subtle.importKey('raw', enc.encode(clean), 'PBKDF2', false, ['deriveBits']), first = new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode('olympus remote|' + c.repo.toLowerCase()), iterations: ROUNDS }, k, 256));
      const id = Array.from(rnd(8), (b) => b.toString(16).padStart(2, '0')).join(''), r = rnd(32), name = typeof navigator !== 'undefined' && /iPad/.test(navigator.userAgent || '') ? 'iPad' : 'iPhone'; sha = tag = null;
      const w = await write(await seal(first, 'p', id, 0, { do: 'pair', r: b64(r), name }, clock()), id); if (!w.ok) return { ok: false, say: w.status === 404 ? 'Your Mac has not opened the door yet. Say "pair my phone" on the Mac, then type the code.' : 'GitHub did not take it. Try again in a minute.' };
      for (let i = 0; i < 20; i++) {
        await wait(2000); const a = await gh('GET', `/contents/mac/${id}.json?ref=${BRANCH}`, null, true); if (a.status !== 200 || !a.d) continue; if (a.d.no) return { ok: false, say: 'That code is not right. Look at the Mac once more.' };
        const h = a.d.hello && await unseal(first, 'm', id, a.d.hello); if (!h) continue; const key = await mac(await hkey(first, 'SHA-256'), cat(enc.encode('olympus pair'), r, un64(h.r)));
        put(ME, { id, key: b64(key), mac: h.name, n: 0, seq: 0, seen: 0, off: w.off, made: clock() }); items = []; save(); told = clock(); return { ok: true, say: `Paired with your ${h.name}.` };
      } return { ok: false, say: 'Your Mac did not answer. Is it on, with Olympus open?' };
    } catch (e) { return { ok: false, say: 'There is no internet right now.' }; }
  }
  // both keep the same records: first what is new there, then what is new here
  async function sync(here) {
    const far = await remote(); here = here || (typeof window !== 'undefined' && window.OS); if (!far || !here || !here.phone) return null; const S = me().sync || {}; let took = 0, gave = 0, clash = [];
    const mineId = (await here.get('sync?since=9e15')).who; if (!mineId) return null;
    for (const [from, to, k, who] of [[far, here, 'far', mineId], [here, far, 'here', S.who || '']]) for (let i = 0; i < 40; i++) {
      const d = await from.get(`sync?since=${S[k] || 0}&to=${k === 'here' ? S.who || '' : who}`); if (!d || d.v !== 1) return null; if (k === 'far') S.who = d.who; if (d.records.length || d.links.length) { const r = await to.post('sync', { take: d }); if (!r || !r.ok) return null; if (k === 'far') took += r.new + r.changed; else gave += r.new + r.changed; clash = clash.concat(r.clash || []); }
      S[k] = d.upto; mine({ sync: S, synced: clock() }); if (!d.more) break;
    } return { took, gave, clash };
  }
  function unpair() { put(ME, null); for (const x of items) { x.state = 'expired'; x.out = { ok: false, off: true, say: 'This phone is not paired any more.' }; done(x); } items = []; tag = sha = null; told = 0; save(); }
  const WHEN = /[,.]?\s*(?:as soon as|when|once|if) (?:my |the )?(?:mac|computer|pc) (?:is|comes|wakes|goes) ?(?:back )?(?:on(?:line)?|up|awake|back)?[.!]?$/i;
  const send = (text, o = {}) => { const keep = o.keep || WHEN.test(text); return add('POST', 'say', { agent: 'jarvis', text: String(text).replace(WHEN, '').trim() }, { keep, text: String(text) }); };
  const hand = (tool, args, text) => add('POST', 'run', { agent: 'jarvis', tool, args: args || {} }, { keep: true, text: String(text || '') });          // one tool call that waits up to 7 days for the Mac (jobs)
  const answer = (id, yes) => add('POST', 'approve', { id, yes: !!yes }, { text: yes ? 'Yes' : 'No' });          // his yes or no is a command like any other: signed, once
  if (typeof document !== 'undefined') { addEventListener('online', () => flush()); document.addEventListener('visibilitychange', () => { if (!document.hidden && live()) { flush(); look(); } }); if (live()) setTimeout(flush, 1500); }
  return { remote, sync, send, hand, answer, pair, flush, poll, drop, unpair, state: () => ({ paired: !!(me() || {}).key, mac: (me() || {}).mac || '', vault: !!vault(), heard: (me() || {}).heard || 0, synced: (me() || {}).synced || 0, fault, items: items.filter((x) => !x.quiet).slice().reverse() }), on: (f) => { ears.add(f); return () => ears.delete(f); } };
}
let one = null; const it = () => (one = one || make());
export const remote = (ms) => it().remote(ms), sync = (here) => it().sync(here), send = (text, o) => it().send(text, o), hand = (tool, args, text) => it().hand(tool, args, text), answer = (id, yes) => it().answer(id, yes), pair = (code) => it().pair(code), unpair = () => it().unpair(), state = () => it().state(), on = (f) => it().on(f);
