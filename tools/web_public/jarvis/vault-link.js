// JARVIS x his Obsidian vault, on the computer and on the phone (owner 2026-12-25: "Claude and Olympus should be connected with obsidian as a whole").
//   computer (Chrome / Edge): he picks his vault folder once; the browser keeps the permission's handle (IndexedDB) and the notes are read straight from the disk.
//   iPhone (no folder access there): the private GitHub copy of the vault through obsidian.js, with the token he pasted (localStorage 'jarvis.vault').
//   neither: a save becomes an obsidian://new link that his Obsidian app opens; a question says how to connect, never a made-up answer.
// PRIVATE: no request is made here. Only obsidian.js talks to a network, to https://api.github.com, for the GitHub path. Nothing of a note is logged, kept in
// localStorage, or handed to an AI: every reply says private: true, and the folder's notes live in this page's memory only.
// Writing is append only: JARVIS/<day>.md in the folder; no note of his is ever overwritten, renamed or deleted.
//   createVaultLink(o) -> { ready, status(), connectFolder(), resume(), disconnect(), connectGitHub({ repo, token }), refresh(), search(q, n), read(titleOrPath), recent(n), recentDays(n),
//                           graph(max), save({ title, text }), onChange(cb), answer(text, x), wants(text), hint(text) }
//   connectFolder(), resume() (both from a click) and connectGitHub() resolve to status(); what went wrong is status().error in plain words, never an exception.
//   recall (12-26, recall.js) = what he told JARVIS himself (people, promises, decisions, facts, the daily note): asked first, his notes add to it; works with no Obsidian at all.
//   search(q, n, { quick: true }) = from what is here already, no note fetched (while he types). Hits: { path, title, name, date, snippet, lines, cover, ... }
//   Every note is known after one request when .olympus/words.json is in the vault (obsidian.js); a note's own words come when it is opened or answers. recentDays(n) = his notes of the last n days
//   status().busy = the notes are being read (done / total). o (tests): { store, storage, kv, fetch, picker, now }
import { createVault, parseNote, tokens, plainText, ymdOf, safePath, nameOf, dateOf, CFG_KEY } from './obsidian.js?v=10';
import { createRecall, recallMatch } from './recall.js?v=5';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), str = (v, n) => String(v == null ? '' : v).slice(0, n || 4000);
const SKIP_DIR = /^(\.|node_modules$)/, MAX_NOTES = 8000, MAX_BYTES = 300000, MAX_DEPTH = 12, SLICE = 12, STALE = 120e3, GH_STALE = 600e3;
const HIDE = /\bblitz\b/i;                                        // a paper test he does not want named: never in an answer, the list or the picture
const rest = () => new Promise((ok) => setTimeout(ok, 0));
const hm = (ms) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(ms)).replace(/\u202f/g, ' '); } catch (_) { return new Date(ms).toISOString().slice(11, 16); } };
const num = (n) => Number(n || 0).toLocaleString('en-US'), folderOf = (p) => (p.indexOf('/') > 0 ? p.slice(0, p.indexOf('/')) : 'Notes');

/* ------------------------------------------------------------------------------------------------ the kept handle */
const memStore = () => { const m = new Map(); return { async get(k) { return m.has(k) ? m.get(k) : null; }, async set(k, v) { m.set(k, v); }, async del(k) { m.delete(k); } }; };
function idbStore() {
  if (typeof indexedDB === 'undefined') return null; let dbp = null;
  const db = () => dbp || (dbp = new Promise((ok, no) => { const r = indexedDB.open('jarvis-vault-link', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => ok(r.result); r.onerror = () => { dbp = null; no(r.error); }; }));
  const tx = (mode, fn) => db().then((d) => new Promise((ok, no) => { const t = d.transaction('kv', mode), q = fn(t.objectStore('kv')); t.oncomplete = () => ok(q && q.result); t.onerror = t.onabort = () => no(t.error); }));
  return { get: (k) => tx('readonly', (s) => s.get(k)).then((v) => (v == null ? null : v), () => null), set: (k, v) => tx('readwrite', (s) => s.put(v, k)).catch(() => {}), del: (k) => tx('readwrite', (s) => s.delete(k)).catch(() => {}) };
}

/* ------------------------------------------------------------------------------------------------ his own words of a note */
const SEP = /^[\s|:*_=~-]*$|^%%|^<!--|^\^[\w-]+$/;
const ONLY_LINKS = /^\s*(?:[-*+]\s+)?(?:!?\[\[[^\]\n]+\]\][ \t,|]*)+$/gm;
const linesOf = (note) => { const own = [note.title, nameOf(note), 'in one line'].map((x) => x.toLowerCase()); return plainText(note.text.replace(ONLY_LINKS, '')).split(/\r?\n/).map((l) => l.replace(/^\s*(?:>\s?)+/, '').replace(/^\[![\w-]+\][+-]?\s*/, '').replace(/^\s*[-*+]\s+/, '').replace(/\s+/g, ' ').trim()).filter((l) => l && !SEP.test(l) && !HIDE.test(l) && !own.includes(l.toLowerCase())); };      // its title is said already
/** the 2 to 4 lines of a note nearest to the question -> { lines, near: share of the question's weight those lines hold, one: the same for the title and the best single line, terms } */
function passage(note, qt, idf) {
  const ls = linesOf(note), all = qt.reduce((a, t) => a + idf(t), 0) || 1; if (!ls.length) return { lines: [], near: 0, one: 0, terms: 0 };
  const has = ls.map((l) => { const s = new Set(tokens(l)); return qt.filter((t) => s.has(t)); }); let best = { s: -1, i: 0, w: 1, n: 0 };
  for (let i = 0; i < ls.length; i++) { if (!has[i].length) continue; const seen = new Set(); let v = 0; for (let w = 1; w <= 4 && i + w <= ls.length; w++) { for (const t of has[i + w - 1]) if (!seen.has(t)) { seen.add(t); v += idf(t); } const s = v - 0.04 * w * all; if (s > best.s + 1e-9) best = { s, i, w, n: seen.size, v }; } }
  let { i, w } = best; if (w < 2 && i + w < ls.length) w = Math.min(3, ls.length - i); let skip = 0; if (w < 2 && i > 0) { i--; w++; skip = 1; }
  const out = []; let len = 0; for (const l of ls.slice(i, i + w)) { const x = l.length > 260 ? l.slice(0, 257).replace(/\s+\S*$/, '') + '...' : l; if (out.length >= 2 && len + x.length > 480) break; out.push(x); len += x.length; }
  const tt = new Set(tokens(note.title)), one = has.reduce((m, h) => Math.max(m, h.length ? qt.reduce((a, t) => a + (tt.has(t) || h.includes(t) ? idf(t) : 0), 0) : 0), 0);
  return { lines: out, skip, near: Math.max(0, (best.v || 0) / all), one: one / all, terms: best.n };
}

/* ------------------------------------------------------------------------------------------------ what he asked */
const V = '(?:obsidian|vault)', NB = '(?:obsidian(?: vault| notes?)?|vault(?: notes?)?|notes?)', ABOUT = '(?:about|on|regarding|for)', MY = '(?:my |the |our )?';
// the pages of this site he can go on to (only on a page: a file in a test has none)
const SITE = (() => { try { const u = new URL('../renaissance/', import.meta.url).href; return /^https?:/.test(u) ? u : ''; } catch (_) { return ''; } })();
const brainAt = (k, v) => (SITE ? `${SITE}second-brain.html#${k}=${encodeURIComponent(v)}` : ''), linkTo = (...L) => L.filter((x) => x[0]).map(([href, label]) => ({ href, label }));
const WHEN = (d, o) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', ...o }); } catch (_) { return d; } };
const clean = (t) => str(t, 4000).replace(/[\u2019\u2018]/g, "'").replace(/[\u201c\u201d]/g, '"').trim().replace(/^(?:(?:please|jarvis|hey|ok|okay|so|and|can you|could you|will you|go ahead and|just|now)[, ]+)+/i, '').trim();
const topic = (s) => str(s, 200).replace(/[?!.\s]+$/, '').replace(/^["']|["']$/g, '').replace(/\s+(?:please|for me|again|in (?:my |the )?(?:obsidian|vault|notes?))$/i, '').trim();
const RX = [
  ['status', new RegExp(`^(?:is |are )?${MY}${V}(?: vault| notes?)? (?:is )?(?:connected|linked|hooked up|synced|working|on|online|status)(?: (?:yet|now|to (?:you|jarvis|olympus)|right now|here))*\\W*$`, 'i')],
  ['status', new RegExp(`^(?:are you|is jarvis|is olympus|are we) (?:connected|linked|hooked up) (?:to|with) ${MY}(?:${V}|notes)(?: vault)?\\W*$`, 'i')],
  ['connect', new RegExp(`^(?:how (?:do|can|to) (?:i |you )?)?(?:connect|link|set ?up|hook up) (?:to |you to |up )?${MY}${V}(?: vault| notes)?(?: to (?:you|jarvis|olympus))?\\W*$`, 'i')],
  ['recent', new RegExp(`^(?:what(?:'s| is|s| do i have) in |show(?: me)? |open |read(?: me)? |list )my ${NB}\\W*$|^(?:what (?:are|were) |show(?: me)? |read(?: me)? |list )?my (?:last|latest|newest|recent|most recent) (?:\\d+ )?${NB}\\W*$|^what (?:did|have) i (?:write|wrote|written|note|noted)(?: down)? (?:lately|recently|today|this week|last)(?: in ${MY}${NB})?\\W*$`, 'i')],
  ['recent', /^(?:what(?:'s| is)|show(?: me)?|which notes are) new in (?:my |the )?(?:obsidian|vault|notes)\W*$/i],
  ['ask', new RegExp(`^what (?:do|does|did) (?:my |our )(?:own )?${NB} (?:say|have|tell me|tell|mention|know|got)(?: ${ABOUT}| of)? (.+)$`, 'i')],
  ['ask', new RegExp(`^(?:what(?:'s| is|s| do i have)|is there anything|anything|do i have anything) in (?:my )${NB} ${ABOUT} (.+)$`, 'i')],
  ['ask', new RegExp(`^(?:search|look (?:through|in|up in|into)|check|scan|go through|ask|dig through) (?:my |the |our )?${NB} (?:${ABOUT} |to see (?:if|what) (?:i |it )?)?(.+)$`, 'i')],
  ['ask', new RegExp(`^(?:search|search for|look up|look for|find) (.+?) (?:in|inside|from) (?:my |the |our )${NB}\\W*$`, 'i')],
  ['ask', new RegExp(`^what (?:did|have) i (?:write|wrote|written|say|said|note|noted|jot|jotted)(?: down)? ${ABOUT} (.+)$`, 'i')],
  ['ask', new RegExp(`^(?:do i have|have i got|did i (?:write|make|take|have)|is there|are there) (?:a |an |any |some )?(?:obsidian )?notes? ${ABOUT} (.+)$`, 'i')],
  ['read', new RegExp(`^(?:read|open|show|pull up|bring up)(?: me)? (?:my |the )?(?:obsidian )?note (?:called |named |titled |on |about |for )?(.+)$`, 'i')],
  ['read', new RegExp(`^(?:read|open|show|pull up|bring up)(?: me)? my (.+?) note\\W*$`, 'i')],
  ['ask', new RegExp(`^(?:find|get|show|look up|where(?:'s| is))(?: me)? (?:my |the |any )?(?:obsidian )?notes? (?:${ABOUT}|called|named|titled|that says?|with) (.+)$`, 'i')],
  ['ask', new RegExp(`^(?:my|any) notes ${ABOUT} (.+)$`, 'i')],
];
const TO = '(?:to|in|into|on)', LAST = "(?:that|this|it|the (?:last |whole )?(?:answer|reply|thing)|your (?:last )?answer|what you (?:just )?said|the last (?:one|thing|answer))", SAVE = '(?:save|put|add|store|keep|send|write|log|drop|file|copy|stick|note|jot|record|write down|jot down|note down)';
const SAVES = [
  [new RegExp(`^${SAVE}(?: ${LAST})?(?: down)? ${TO} ${MY}${NB}(?: for (?:me|later))?\\W*$`, 'i'), 0],
  [new RegExp(`^${SAVE}(?: this| a note| this note| a line)? ${TO} ${MY}${V}(?: vault| notes?)?(?: that\\b|\\s*[:,-]|\\s)\\s*(.+)$`, 'is'), 1],
  [new RegExp(`^(?:make|take|create|add) (?:a |an )?(?:new )?(?:obsidian note|note ${TO} ${MY}${V}(?: vault)?)(?: that| saying| about|\\s*[:,-])\\s*(.+)$`, 'is'), 1],
  [new RegExp(`^${SAVE}(?: down)?(?: that|\\s*:)? (.+?) ${TO} ${MY}${V}(?: vault| notes?)?\\W*$`, 'is'), 1],
  [/^(?:obsidian )?note\s*:\s*(.+)$/is, 1],
];
/** -> { k: 'status' | 'connect' | 'recent' | 'ask' | 'read' | 'save', q?, text?, last?, named: he said Obsidian or vault } | null. The published brain ("what's in the obsidian", "what have we learned") stays with connect.js. */
export function vaultMatch(t0) {
  const t = clean(t0); if (!t || t.length > 3900) return null; const named = new RegExp(`\\b${V}\\b`, 'i').test(t);
  if (/^what(?:'s| is|s) in the (?:obsidian|vault)\W*$/i.test(t)) return null;
  for (const [rx, i] of SAVES) { const m = rx.exec(t); if (!m) continue; if (!i) return { k: 'save', last: true, named }; const text = m[1].trim(); return text.length > 1 && !/^(?:in|up|out|on|me)$/i.test(text) ? { k: 'save', text, named } : null; }
  for (const [k, rx] of RX) { const m = rx.exec(t); if (!m) continue; const q = topic(m[1]); if (/^(?:ask|read)$/.test(k) && (!q || /^personal\b/i.test(q))) continue; return { k, q, named }; }
  return null;
}
// words of a question that name nothing in a note
const FILL = /\b(?:whats|what's|wheres|where's|whos|who's|hows|how's|whens|tell|know|show|find|give|much|many|long|old|name|called|things?|stuff|please|jarvis|remember|again|need|want|should|would|could|going|gonna|say|said|me|get|got|here|there|really|exactly|actually)\b/gi;
export const HOW = 'On your iPhone, tap the Obsidian box on Home and paste its key once. On your computer, open the JARVIS page, then Settings, then Your Obsidian, and pick the vault folder once.';

/* ------------------------------------------------------------------------------------------------ the link */
export function createVaultLink(o0) {
  const o = isObj(o0) ? o0 : {}, store = o.store || idbStore() || memStore(), subs = new Set();
  const nowMs = () => { const t = typeof o.now === 'function' ? +o.now() : Date.now(); return Number.isFinite(t) ? t : Date.now(); };
  const picker = () => (typeof o.picker === 'function' ? o.picker : typeof globalThis.showDirectoryPicker === 'function' ? (x) => globalThis.showDirectoryPicker(x) : null);
  const ghCfg = () => { try { const s = o.storage || (typeof localStorage !== 'undefined' ? localStorage : null), c = s ? JSON.parse(s.getItem(CFG_KEY) || 'null') : null; return !!(isObj(c) && c.repo && c.token); } catch (_) { return false; } };
  let kind = 'none', dir = null, name = '', canWrite = false, needsClick = false, error = '', at = 0, whole = false, prog = null, busy = null, gh = null, saveQ = Promise.resolve(), lastPath = '', gen = 0;
  let E = new Map(), df = new Map(), sum = 0;                      // path -> { n: note, mt, sz, h, d } ; the words' document counts ; all lengths together
  const emit = () => { const s = status(); for (const cb of [...subs]) { try { cb(s); } catch (_) { /* its own */ } } };
  const isOn = () => (kind === 'folder' && !needsClick) || kind === 'github';
  function status() { return { on: isOn(), kind, name, notes: E.size, at, error, canFolder: !!picker(), needsClick, canWrite: isOn() && canWrite, busy: !!busy && !whole, done: prog ? prog[0] : E.size, total: prog ? prog[1] : E.size }; }
  const wipe = () => { gen++; E = new Map(); df = new Map(); sum = 0; at = 0; whole = false; prog = null; busy = null; lastPath = ''; };

  /* the word index: one note at a time, so the page never waits for all of them */
  const dropDoc = (p) => { const e = E.get(p); if (!e) return; for (const t of e.d.tf.keys()) { const c = df.get(t) - 1; if (c > 0) df.set(t, c); else df.delete(t); } sum -= e.d.len; E.delete(p); };
  function addDoc(n, x) {
    dropDoc(n.path); const tf = new Map(), tt = tokens(n.title), hd = tokens(n.headings.join(' ')), tg = tokens(n.tags.join(' ')), add = (l, w) => { for (const t of l) tf.set(t, (tf.get(t) || 0) + w); };
    add(tt, 3); add(hd, 2); add(tg, 2); add(tokens(n.text), 1); let len = 0; for (const v of tf.values()) len += v; for (const t of tf.keys()) df.set(t, (df.get(t) || 0) + 1); sum += len;
    E.set(n.path, { ...x, n, d: { tf, len, tt: new Set(tt), tg: new Set(tg.concat(hd)), low: (n.title + ' ' + n.text).toLowerCase() } });
  }
  const deep = (t) => { try { return kind === 'github' && gh && gh.deep ? gh.deep(t) : NONE; } catch (_) { return NONE; } }, NONE = new Set();          // the notes that hold it further down than the lines this phone has
  const dfOf = (t) => (df.get(t) || 0) + deep(t).size, idf = (t) => { const d = dfOf(t); return Math.log(1 + Math.max(0, E.size - d + 0.5) / (d + 0.5)); };

  /* the folder: every .md file, then only the changed ones */
  async function walk(root, my) {
    const out = []; let q = [[root, '', 0]], t0 = Date.now();
    while (q.length && out.length < MAX_NOTES) {
      const [d, base, deep] = q.shift(), kids = [];
      for await (const [nm, h] of d.entries()) { if (h.kind === 'directory') { if (!SKIP_DIR.test(nm) && deep < MAX_DEPTH) kids.push([h, base + nm + '/', deep + 1]); } else if (/\.md$/i.test(nm) && nm[0] !== '.') out.push([base + nm, h]); if (Date.now() - t0 > SLICE) { await rest(); if (my !== gen) return null; t0 = Date.now(); } }
      q = q.concat(kids);
    }
    return out.slice(0, MAX_NOTES);
  }
  async function readFolder() {
    const my = gen, files = await walk(dir, my); if (!files) return; if (!files.length) throw Object.assign(new Error('There are no notes in that folder. Pick the folder that Obsidian opens as your vault.'), { plain: true });
    const have = new Set(files.map((f) => f[0])); for (const p of [...E.keys()]) if (!have.has(p)) dropDoc(p);
    let t0 = Date.now(), done = 0; prog = [0, files.length];
    for (let i = 0; i < files.length; i += 64) {
      const got = await Promise.all(files.slice(i, i + 64).map(async ([p, h]) => { try { const f = await h.getFile(), e = E.get(p); if (e && e.mt === f.lastModified && e.sz === f.size) { e.h = h; return null; } return { p, h, mt: f.lastModified, sz: f.size, text: await (f.size > MAX_BYTES && typeof f.slice === 'function' ? f.slice(0, MAX_BYTES) : f).text() }; } catch (_) { return null; } }));
      if (my !== gen) return;
      for (const g of got) { done++; if (g) addDoc(parseNote(g.p, g.text), { mt: g.mt, sz: g.sz, h: g.h }); if (Date.now() - t0 > SLICE) { await rest(); if (my !== gen) return; t0 = Date.now(); } }
      prog = [done, files.length]; if (i % 256 === 192) emit();
    }
    at = nowMs();
  }
  /* the GitHub copy: what this phone has cached first, then what changed there (obsidian.js reads 400 new notes a round) */
  async function takeGh(my) { const l = (await gh.all()).filter((n) => isObj(n) && n.path), have = new Set(l.map((n) => n.path)); if (my !== gen) return; let t0 = Date.now(); for (const p of [...E.keys()]) if (!have.has(p)) dropDoc(p); for (const n of l) { const e = E.get(n.path); if (e && e.n === n) continue; addDoc(n, { mt: dateOf(n) ? Date.parse(dateOf(n) + 'T12:00:00Z') : n.sha ? 0 : (+n.seen || 0) * 1000, sz: n.len }); if (Date.now() - t0 > SLICE) { await rest(); if (my !== gen) return; t0 = Date.now(); } } at = gh.status().at || at; if (E.size) whole = true; }
  async function readGh(force) {
    const my = gen; await takeGh(my); if (my !== gen) return; if (whole) emit(); if (!force && at && nowMs() - at < GH_STALE) return;
    for (let i = 0, was = -1; i < 24 && my === gen; i++) { const s = await gh.sync(); error = s.state === 'error' ? s.error : ''; await takeGh(my); if (s.state !== 'partial' || E.size === was) break; was = E.size; emit(); }
  }
  function refresh(force) {
    if (busy) return busy; if (!isOn()) return Promise.resolve(status()); const my = gen;
    const p = (kind === 'folder' ? readFolder() : readGh(force)).then(() => { if (my === gen) { whole = true; if (kind === 'folder') error = ''; } }, (e) => { if (my === gen) lost(e); }).then(() => { if (my === gen) { busy = null; prog = null; emit(); } return status(); });
    busy = p; emit(); return p;
  }
  function lost(e) {                                              // the folder moved, or the browser took the permission back
    if (e && e.plain) { error = e.message; return; }
    if (kind === 'folder' && e && /NotAllowed|Security/.test(e.name || '')) { needsClick = true; canWrite = false; error = ''; return; }
    error = kind === 'folder' ? 'I could not read that folder. Is it still there? Connect it again.' : 'I could not read the GitHub copy just now.';
  }
  const freshen = () => { if (!busy && isOn() && nowMs() - at > (kind === 'folder' ? STALE : GH_STALE)) refresh().catch(() => {}); };
  const allow = async (h, ask) => { const f = ask ? 'requestPermission' : 'queryPermission'; for (const mode of ['readwrite', 'read']) { try { if (typeof h[f] !== 'function' || (await h[f]({ mode })) === 'granted') return mode; } catch (_) { /* the next */ } if (ask) break; } return ''; };

  function useGitHub() { if (!ghCfg()) return false; gh = gh && gh.status().connected ? gh : createVault({ storage: o.storage, kv: o.kv, fetch: o.fetch, now: o.now }); if (!gh.status().connected) return false; wipe(); kind = 'github'; name = gh.status().repo.split('/').pop(); canWrite = true; error = ''; return true; }
  async function openFolder(h, mode) { if (kind !== 'folder' || dir !== h) wipe(); kind = 'folder'; dir = h; name = str(h.name, 80); needsClick = false; canWrite = mode === 'readwrite'; error = ''; await refresh(); return status(); }
  const ready = (async () => {
    try {
      const k = await store.get('folder');
      if (isObj(k) && k.handle) { const mode = await allow(k.handle, false); if (kind !== 'none') return status(); if (mode) { openFolder(k.handle, mode).catch(() => {}); return status(); } dir = k.handle; kind = 'folder'; name = str(k.name || k.handle.name, 80); needsClick = true; }
    } catch (_) { /* no folder kept */ }
    try { if (kind !== 'folder' || needsClick) { const click = needsClick; if (useGitHub()) { needsClick = click; refresh().catch(() => {}); } } } catch (_) { /* off */ }
    emit(); return status();
  })().catch(() => status());

  async function connectFolder() {
    const pick = picker(); if (!pick) { error = 'This browser cannot open a folder. Use Chrome or Edge on your computer, or the GitHub way on your phone.'; emit(); return status(); }
    let h = null; try { h = await pick({ id: 'obsidian', mode: 'readwrite' }); } catch (e) { error = e && e.name === 'AbortError' ? 'No folder was picked.' : 'The browser did not open that folder. Try again.'; emit(); return status(); }
    const mode = await allow(h, false) || await allow(h, true); if (!mode) { error = 'The browser did not allow that folder. Press Connect Obsidian again and choose Allow.'; emit(); return status(); }
    const was = { kind, dir, name, canWrite, needsClick }; await openFolder(h, mode);
    if (E.size) await store.set('folder', { handle: h, name: str(h.name, 80) });
    else { const why = error; wipe(); ({ kind, dir, name, canWrite, needsClick } = was); if (isOn()) refresh().catch(() => {}); error = why; emit(); }      // not a vault: what was connected before stays
    return status();
  }
  async function resume() {
    if (!dir) { if (!isOn() && useGitHub()) await refresh(); return status(); }
    if (kind === 'folder' && !needsClick) return refresh();
    const mode = await allow(dir, true); if (!mode) { error = 'The browser did not allow the folder. Press the button again and choose Allow.'; emit(); return status(); }
    return openFolder(dir, mode);
  }
  async function connectGitHub(c) {
    const v = createVault({ storage: o.storage, kv: o.kv, fetch: o.fetch, now: o.now });
    try { await v.connect(isObj(c) ? c : {}); } catch (e) { error = str(e && e.message, 200) || 'GitHub did not answer. Try again.'; emit(); return status(); }
    gh = v; if (kind === 'folder' && !needsClick) { emit(); return status(); } const click = needsClick; useGitHub(); needsClick = click; await refresh(true); return status();
  }
  async function disconnect() { const g = gh || (ghCfg() ? createVault({ storage: o.storage, kv: o.kv, fetch: o.fetch, now: o.now }) : null); wipe(); kind = 'none'; dir = null; name = ''; canWrite = false; needsClick = false; error = ''; gh = null; await store.del('folder'); if (g) await g.disconnect(); emit(); return status(); }

  /* ---------------------------------------------------------------------------------------------- reading */
  async function settled() { await ready; if (kind === 'none' && useGitHub()) refresh().catch(() => {}); if (!busy || whole) freshen(); while (busy && !whole) await Promise.race([busy, new Promise((ok) => setTimeout(ok, 120))]); return isOn(); }
  async function search(q, n, x) {
    if (!(await settled())) return []; const qt = [...new Set(tokens(q))]; if (!qt.length) return [];
    const k1 = 1.4, b = 0.75, avg = sum / Math.max(1, E.size), w = qt.map(idf), D = qt.map(deep), all = w.reduce((a, x) => a + x, 0) || 1, out = [], phrase = str(q, 200).toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim(), today = nowMs(); let t0 = Date.now();
    for (const e of [...E.values()]) {
      const d = e.d; let s = 0, hit = 0, held = 0, inTitle = 0, inTag = 0;
      for (let i = 0; i < qt.length; i++) { const f = d.tf.get(qt[i]) || (e.n.short && D[i].has(e.n.path) ? 1 : 0); if (!f) continue; hit++; held += w[i]; if (d.tt.has(qt[i])) inTitle++; if (d.tg.has(qt[i])) inTag++; s += w[i] * (f * (k1 + 1)) / (f + k1 * (1 - b + (b * d.len) / avg)); }
      if (s <= 0 || HIDE.test(e.n.path)) continue;
      s *= 1 + 0.5 * (inTitle / qt.length) + 0.2 * (inTag / qt.length); s *= 0.4 + 0.6 * (held / all); if (qt.length > 1 && phrase.length > 4 && d.low.includes(phrase)) s *= 1.25;
      if (e.n.daily) { const age = (today - Date.parse(e.n.daily + 'T12:00:00Z')) / 864e5; if (age >= -1 && age < 30) s *= 1 + 0.12 * (1 - Math.max(0, age) / 30); } if (/^(?:JARVIS|OLYMPUS\/(?:Inbox|Logs))\//.test(e.n.path)) s *= 0.8;      // what JARVIS wrote itself ranks below his own notes
      out.push([s, e, held / all, inTitle, hit]); if (Date.now() - t0 > SLICE) { await rest(); t0 = Date.now(); }
    }
    const top = out.sort((x, y) => y[0] - x[0]).slice(0, Math.max(1, n || 5)), my = gen;
    if (!(x && x.quick)) await Promise.all(top.slice(0, 3).map(async (t) => { if (!t[1].n.short || t[2] < 0.5) return; const v = await entire(t[1].n); if (v && my === gen) t[1] = { n: v }; }));          // the best ones answer with their own words, not with their first lines
    return top.map(([s, e, cover, inTitle, hit]) => { const p = passage(e.n, qt, idf); return { path: e.n.path, title: e.n.title, name: nameOf(e.n), date: dateOf(e.n), snippet: p.lines.join(' ').slice(0, 300), score: Math.round(s * 1000) / 1000, lines: p.lines, skip: p.skip || 0, cover: Math.round(cover * 100) / 100, near: Math.round(p.near * 100) / 100, one: Math.round(p.one * 100) / 100, terms: hit, inTitle }; });
  }
  /** the whole note, when this phone only has its first lines (the GitHub way); the index learns it too */
  async function entire(n) { if (!n || !n.short || !gh || !gh.full) return n; const my = gen, v = await Promise.race([gh.full(n.path), new Promise((ok) => { const t = setTimeout(ok, 6000, null); if (t && t.unref) t.unref(); })]); if (!v || v.short || my !== gen) return n; const e = E.get(n.path); if (e && e.n === n) addDoc(v, { mt: e.mt, sz: v.len }); return v; }
  async function find(x) {
    const t = str(x, 300).trim().toLowerCase().replace(/\.md$/, ''); if (!t || !(await settled())) return null; const l = [...E.values()].filter((e) => !HIDE.test(e.n.path)), T = (e) => e.n.title.toLowerCase(), H = (e) => nameOf(e.n).toLowerCase(), short = (a, b) => a.n.title.length - b.n.title.length;
    return l.find((e) => e.n.path.toLowerCase().replace(/\.md$/, '') === t) || l.find((e) => T(e) === t) || l.find((e) => H(e) === t) || l.filter((e) => T(e).startsWith(t) || H(e).startsWith(t)).sort(short)[0] || l.filter((e) => T(e).includes(t) || H(e).includes(t)).sort(short)[0] || (() => { const q = tokens(t); return q.length ? l.filter((e) => { const h = new Set(tokens(H(e))); return q.every((w) => e.d.tt.has(w) || h.has(w)); }).sort(short)[0] : null; })() || null;
  }
  async function read(x) {
    const e = await find(x); if (!e) return null; let n = await entire(e.n); if (e.h) { try { const f = await e.h.getFile(); n = parseNote(n.path, await f.text()); } catch (_) { /* as it was read */ } }
    return { title: nameOf(n), file: n.title, path: n.path, text: plainText(n.text.replace(/^(\s*>\s*)\[![\w-]+\][+-]?[ \t]*/gm, '$1')).split('\n').filter((l) => !HIDE.test(l)).join('\n').replace(/\n{3,}/g, '\n\n').trim() };
  }
  async function recent(n) { if (!(await settled())) return []; return [...E.values()].filter((e) => !HIDE.test(e.n.path)).sort((a, b) => b.mt - a.mt || a.n.path.localeCompare(b.n.path)).slice(0, Math.max(1, n || 5)).map((e) => ({ path: e.n.path, title: kind === 'github' ? nameOf(e.n) : e.n.title, date: dateOf(e.n), at: e.mt || 0 })); }
  // what HE wrote or said in the last n days: not the trading notes the PC draws, not Claude's log, not when a video came out
  const DRAWN = /^(?:ZEUS Brain|Video library|Claude\/Log)\//;
  async function recentDays(n) { if (!(await settled())) return []; const to = ymdOf(nowMs()), from = ymdOf(nowMs() - (Math.max(1, n || 7) - 1) * 864e5), dayOf = (e) => dateOf(e.n) || (e.mt ? ymdOf(e.mt) : ''); return [...E.values()].filter((e) => !HIDE.test(e.n.path) && !DRAWN.test(e.n.path)).map((e) => ({ path: e.n.path, title: nameOf(e.n), date: dayOf(e) })).filter((x) => x.date >= from && x.date <= to).sort((a, b) => b.date.localeCompare(a.date) || a.path.localeCompare(b.path)); }
  /** the picture: the most linked notes and the links between them */
  async function graph(max) {
    if (!(await settled())) return { nodes: [], links: [] }; const l = [...E.values()].map((e) => e.n).filter((n) => !HIDE.test(n.path)), by = new Map(), deg = new Array(l.length).fill(0), pairs = new Set();
    l.forEach((n, i) => { const f = n.path.replace(/\.md$/i, '').toLowerCase(); for (const k of [f.split('/').pop(), n.title.toLowerCase(), f]) if (!by.has(k)) by.set(k, i); });
    l.forEach((n, i) => { for (const x of n.links) { const k = x.toLowerCase().replace(/\.md$/, ''), j = by.has(k) ? by.get(k) : by.get(k.split('/').pop()); if (j == null || j === i) continue; const p = i < j ? i * 1e5 + j : j * 1e5 + i; if (!pairs.has(p)) { pairs.add(p); deg[i]++; deg[j]++; } } });
    const top = l.map((_, i) => i).sort((a, b) => deg[b] - deg[a] || l[a].path.localeCompare(l[b].path)).slice(0, Math.max(1, max || 120)), pos = new Map(top.map((i, k) => [i, k]));
    return { nodes: top.map((i) => ({ id: l[i].path, title: l[i].title, group: folderOf(l[i].path), n: deg[i] })), links: [...pairs].map((p) => [Math.floor(p / 1e5), p % 1e5]).filter(([a, b]) => pos.has(a) && pos.has(b)).map(([a, b]) => [pos.get(a), pos.get(b)]) };
  }

  /* ---------------------------------------------------------------------------------------------- writing: append only */
  const link = (act, p) => `obsidian://${act}?` + (kind === 'folder' && name ? `vault=${encodeURIComponent(name)}&` : '') + Object.entries(p).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&');
  function save(x) { const run = () => saveNow(x).catch((e) => ({ ok: false, path: '', uri: '', error: str(e && e.message, 160) })); const p = saveQ.then(run, run); saveQ = p; return p; }      // one after the other: two quick saves never meet
  async function saveNow(x) {
    const text = str(isObj(x) ? x.text : x, 8000).replace(/\r/g, '').replace(/\n{3,}/g, '\n\n').trim(), title = str(isObj(x) ? x.title : '', 200).replace(/\s+/g, ' ').replace(/^[#>\-*+\s]+/, '').trim(); if (!text) return { ok: false, path: '', uri: '', error: 'There is nothing to save.' };
    await ready; const t = nowMs(), day = ymdOf(t), path = `JARVIS/${day}.md`, block = title || text.includes('\n') ? `## ${hm(t)}${title ? ' ' + title : ''}\n\n${text}\n\n` : `- ${hm(t)} ${text}\n`;
    const uri = link('new', { file: path.replace(/\.md$/, ''), content: '\n' + block.slice(0, 1800), append: 'true' }), no = (why) => ({ ok: false, path: '', uri, error: why });
    if (kind === 'github') { const r = await gh.write(block.startsWith('- ') ? 'note' : 'create', title ? `${title}\n${text}` : text, day, { title: `JARVIS ${day}` }), p = r && r.ok && !r.local ? (r.paths || [])[0] : ''; if (!p) return no(str(r && r.error, 160) || 'GitHub did not answer.'); await takeGh(gen); emit(); return { ok: true, path: p, uri: link('open', { file: p }) }; }
    if (kind !== 'folder' || needsClick) return no(needsClick ? 'The browser wants one click to open your folder again.' : 'Obsidian is not connected here.');
    if (!canWrite) return no('The browser may only read that folder.');
    try {
      const d = await dir.getDirectoryHandle('JARVIS', { create: true }), h = await d.getFileHandle(`${day}.md`, { create: true }), old = await (await h.getFile()).text(), add = (old ? (old.endsWith('\n') ? '' : '\n') + (block[0] === '#' && !old.endsWith('\n\n') ? '\n' : '') : `# JARVIS ${day}\n\n`) + block;
      if (!safePath(path)) return no('refused: not a note path'); const w = await h.createWritable({ keepExistingData: true }), size = (await h.getFile()).size;
      try { await w.write({ type: 'write', position: size, data: add }); await w.close(); } catch (e) { try { if (typeof w.abort === 'function') await w.abort(); } catch (_) { /* closed */ } throw e; }      // the browser writes a copy and swaps it in on close: a failure leaves his note as it was
      const f = await h.getFile(), now = await f.text(); if (!now.startsWith(old) || !now.endsWith(add)) return no('I could not check that it was saved.');
      addDoc(parseNote(path, now), { mt: f.lastModified, sz: f.size, h }); emit(); return { ok: true, path, uri: link('open', { file: path }) };
    } catch (e) { if (e && /NotAllowed|Security/.test(e.name || '')) { lost(e); emit(); return no('The browser wants one click to open your folder again.'); } return no('The folder did not take the note. Nothing was changed.'); }
  }

  /* ---------------------------------------------------------------------------------------------- what JARVIS says */
  const reply = (intent, text, x) => ({ intent, text, private: true, from: 'Your Obsidian', links: [], ...(x || {}) });
  const openApp = (p, q) => (kind === 'folder' && name ? { apps: [{ href: link('open', { file: p }), label: 'Open in Obsidian' }] } : { links: linkTo([brainAt('n', p), 'the note'], [q && brainAt('q', q), 'it in the brain']) });
  const howTo = () => (needsClick ? `Your browser wants one click to open your Obsidian folder "${name}" again: open JARVIS and press Open my Obsidian again.` : `Obsidian is not connected here yet. ${HOW}`);
  // not connected: one button to the page with the key, and what there is without it
  const off = (q) => reply('v_off', howTo(), { from: '', ...(needsClick ? {} : { links: linkTo([SITE && SITE + 'os/page.html?p=obsidian', 'the key page'], [q && brainAt('q', q), 'the trading notes on it']) }) });
  const show = (h, q, more) => {
    lastPath = h.path; const weak = h.cover < 0.85, L = h.lines.length > h.skip ? h.lines.slice(h.skip).concat(h.lines.slice(0, h.skip)) : h.lines, called = h.name || h.title, when = h.date && !called.includes(h.date) ? `, ${WHEN(h.date, { month: 'short', day: 'numeric', year: 'numeric' })}` : '';          // the answer itself comes first, where it is from after it
    return reply('v_notes', `${weak ? 'The closest I found: ' : ''}${L.join('\n') || 'There are no words in it yet.'}\n${weak ? 'In the note' : 'Your note'} "${called}"${when}.${more.length ? `\nAlso in: ${more.map((x) => x.name || x.title).join(', ')}.` : ''}`, { from: `Your Obsidian: ${called}`, say: `From your note ${called}. ${L.join(' ')}`, weak, ...openApp(h.path, q) });
  };
  /** how much of the vault this phone has read: null = all of it */
  const partly = () => { if (kind !== 'github' || !gh) return null; const s = gh.status(); return s.total > E.size && (busy || s.state !== 'ok') ? [E.size, s.total] : null; };
  async function ask(q) {
    const words = q.replace(FILL, ' ').trim() || q, end = Date.now() + 9000; let l = await search(words, 6); if (!isOn()) return off(q);
    while ((!l[0] || l[0].cover < 0.5) && partly() && Date.now() < end) { const n = E.size; if (!busy) refresh(true).catch(() => {}); await Promise.race([busy, new Promise((ok) => setTimeout(ok, 700))]); if (E.size !== n || !partly()) l = await search(words, 6); if (!busy && E.size === n) break; }      // never "nothing" while notes are still coming in
    const top = l[0], p = partly(); if (!E.size) return reply('v_none', error || 'I am still reading your notes. Ask again in a moment.');
    if (!top || top.cover < 0.5) return reply('v_none', p ? `I have read ${num(p[0])} of ${num(p[1])} notes so far, nothing about "${q}" yet. I keep reading: ask again in a minute.` : `Nothing in your notes about "${q}".`, { miss: true });
    return show(top, q, l.slice(1).filter((x) => x.cover >= 0.85 && x.score > top.score * 0.45).slice(0, 2));
  }
  async function lately(t) {
    const today = /\btoday\b/i.test(t); if (/\btoday\b|\bweek\b|\blately\b|\brecently\b|\bdid i\b|\bhave i\b/i.test(t)) {
      const L = await recentDays(today ? 1 : 7); if (L.length) { const by = new Map(); for (const x of L) by.set(x.date, (by.get(x.date) || []).concat(x)); const rows = [...by].map(([d, K]) => `${d === ymdOf(nowMs()) ? 'Today' : WHEN(d, { weekday: 'long' })}: ${K.slice(0, 3).map((x) => x.title).join(', ')}${K.length > 3 ? ` and ${num(K.length - 3)} more` : ''}.`); lastPath = L[0].path; return reply('v_recent', `${num(L.length)} ${L.length === 1 ? 'note' : 'notes'} ${today ? 'today' : 'in the last seven days'}.\n${rows.join('\n')}`, kind === 'folder' ? {} : { links: linkTo([SITE && SITE + 'second-brain.html#week', 'the week in the brain']) }); }
      if (today) return reply('v_recent', 'Nothing from today yet.'); }
    const l = await recent(6); return l.length ? reply('v_recent', `Your newest notes: ${l.map((n) => n.title).join(', ')}.\nSay "read my note" and a name.`) : reply('v_none', error || 'I am still reading your notes. Ask again in a moment.');
  }
  async function readOut(q, exact) {
    const n = await read(q); if (!isOn()) return off(); if (!n && partly() && !exact) return ask(q.replace(/^(?:on|about|for) /i, '')); if (!n) return exact ? null : ask(q.replace(/^(?:on|about|for) /i, ''));
    const l = n.text.split('\n').map((x) => x.trim()).filter((x) => x && !SEP.test(x) && x.toLowerCase() !== n.title.toLowerCase()); lastPath = n.path; let out = [], len = 0; for (const x of l) { if (out.length >= 14 || len + x.length > 1300) break; out.push(x); len += x.length; } if (!out.length && l[0]) out = [l[0].slice(0, 1300)];
    return reply('v_note', `"${n.title}":\n${out.join('\n') || 'There are no words in it yet.'}${out.length < l.length ? `\n(${num(l.length - out.length)} more ${l.length - out.length === 1 ? 'line' : 'lines'} in the note.)` : ''}`, { from: `Your Obsidian: ${n.title}`, say: `${n.title}. ${out.slice(0, 5).join(' ')}`, ...openApp(n.path) });
  }
  async function keep(m, x) {
    const text = m.last ? str(x && x.last, 8000).trim() : m.text; if (!text) return reply('v_save', 'There is no answer to save yet. Say "note:" and your words, and I write them down.', { from: '' });
    const r = await save({ title: m.last ? str(x && x.lastQ, 160) : '', text }); if (r.ok) return reply('v_save', `Saved in your Obsidian: ${r.path}`, { say: 'Saved in your Obsidian.', from: `Your Obsidian: ${r.path}`, ...(kind === 'folder' ? { apps: [{ href: r.uri, label: 'Open in Obsidian' }] } : {}) });
    return reply('v_save', `Not saved yet. ${isOn() && r.error ? r.error.replace(/[.]?$/, '.') : howTo()}${r.uri ? '\nOr tap Save in Obsidian: your Obsidian app opens and adds it.' : ''}`, { from: '', say: 'Not saved yet. Tap Save in Obsidian, and your app adds it.', ...(r.uri ? { apps: [{ href: r.uri, label: 'Save in Obsidian' }] } : {}) });
  }
  function told() {
    const s = status(); if (!s.on) return reply('v_status', needsClick ? `Almost. ${howTo()}` : `No, not on this device yet. ${HOW}${error ? '\n' + error : ''}`, { from: '' });
    const n = busy && !whole ? 'I am reading your notes now.' : `${num(s.notes)} notes${at ? `, read at ${hm(at)}` : ''}.`; return reply('v_status', `Yes. ${kind === 'folder' ? `Your Obsidian folder "${name}" is connected on this computer` : 'Your private GitHub copy of Obsidian is connected here'}: ${n}${s.canWrite ? '' : ' I may read it, not write in it.'}${error ? '\n' + error : ''}`);
  }
  const MORE = /^(?:read|open|show)(?: me)?(?: it| that| that note| (?:the|that) (?:whole|full|rest of the)?\s*(?:note|thing)| more)(?: (?:to me|out loud))?\W*$|^(?:more|the whole note|keep reading|what else does it say)\W*$/i, NEXT = /^(?:and |so )?(?:what about |how about |about |and )(?!the time|you\b|what|how|when|where|who|why|is\b|are\b|do\b|does\b|did\b|can\b|should\b|save\b)(?:about )?(.{2,60}?)\W*$/i;
  const after = (t, x) => (isOn() && x && x.after ? (MORE.test(clean(t)) && lastPath ? { k: 'more' } : (() => { const m = NEXT.exec(str(t, 90).trim()); return m ? { k: 'ask', q: topic(m[1]), next: true } : null; })()) : null);
  /** is this one for the vault? x: { after: his last answer came from the vault, other: another part of JARVIS (Personal, act.js) can take it } */
  const recall = (() => { try { return createRecall({ storage: o.storage, now: nowMs, save: (x) => save(x) }); } catch (_) { return null; } })();
  const mine = (t) => { try { return !!recall && recall.match(t); } catch (_) { return false; } };
  // what he told JARVIS, and what his own notes say about the same thing; null = the vault alone
  async function fromMemory(t) {
    let r = null; try { r = await recall.answer(t); } catch (_) { r = null; } if (!r) return null; const v = vaultMatch(t), q = v && v.k === 'ask' ? v.q : ''; if (!q) return r;
    if (!isOn()) return r.miss ? { ...r, intent: 'v_none' } : r; const h = await ask(q); if (r.miss) return h && !h.miss ? h : { ...r, intent: 'v_none', text: `Nothing about ${q}: you have not told me, and your notes do not say.` };
    return h && h.intent === 'v_notes' && !h.weak ? { ...r, text: `${r.text}
${'Also in your notes: ' + h.text}`, from: `${r.from} | ${h.from}`, ...(h.apps ? { apps: h.apps } : {}) } : r;
  }
  const wants = (t, x) => { if (mine(t)) return { k: 'memory', q: str((recallMatch(t) || {}).q, 160), named: false }; const m = vaultMatch(t); if (!m) return after(t, x); if (m.named) return m; const other = !!(x && x.other); if (isOn()) return m.k === 'recent' && other ? null : m; return !other && (/\b(?:my|i)\b/i.test(t) || m.k === 'read') ? m : null; };
  /** his question or order -> { text, say, from, private: true, intent, apps?, miss?, weak? } | null. x: { last, lastQ, after, other } */
  async function answer(t, x) {
    await ready; const m = wants(t, x); if (!m) return null; if (m.k === 'memory') return fromMemory(t); if (m.k === 'status') return told(); if (m.k === 'connect') return isOn() ? told() : off(); if (m.k === 'save') return keep(m, x); if (!isOn() && !(kind === 'none' && ghCfg())) return off(m.q);
    if (m.k === 'more') return readOut(lastPath); if (m.k === 'read') return readOut(m.q);
    if (m.k === 'recent') return lately(t);
    const r = await ask(m.q); return m.next && (r.miss || r.weak) ? null : r;
  }
  /** nobody else knew: only a clearly good note, else null. All of the question's weight in the title, or nearly all of it (two words or more) in one line of the note */
  async function hint(t) {
    await ready; if (!isOn()) return null; const q = clean(t).replace(FILL, ' '), qt = [...new Set(tokens(q))]; if (!qt.length || qt.length > 14) return null;
    const l = await search(q, 4), h = l.find((x) => x.lines.length && ((x.inTitle === qt.length && (qt.length > 1 || dfOf(qt[0]) <= Math.max(3, E.size * 0.01))) || (qt.length > 1 && x.terms > 1 && x.one >= 0.8) || (qt.length === 1 && qt[0].length > 4 && x.one === 1 && dfOf(qt[0]) <= 3)));
    if (!h) return null; lastPath = h.path; return reply('v_notes', `From your notes: ${h.lines.slice(h.lines.length > h.skip ? h.skip : 0).join('\n')}`, { from: `Your Obsidian: ${h.name || h.title}`, ...openApp(h.path, q.trim()) });
  }
  return { ready, status, connectFolder, resume, disconnect, connectGitHub, refresh: () => refresh(true), search, read, recent, recentDays, graph, save, answer, wants, hint, recall, onChange(cb) { if (typeof cb !== 'function') return () => {}; subs.add(cb); return () => subs.delete(cb); } };
}
export default createVaultLink;
