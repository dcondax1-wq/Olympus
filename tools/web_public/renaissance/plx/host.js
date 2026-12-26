/* THE PLANNER'S PARTS, the host (wave 12-26, lane p-host). The planner puts <div data-plx="SLOT"></div> where parts may sit; this file finds
 * them, loads the parts named in manifest.json and keeps each one alive while the planner redraws around it. One part that breaks is
 * folded into a calm card: the page and the other parts go on. The contract for a part: README.md. The pure half: plxcore.js.
 *
 * Load it BEFORE planner.js:  <script type="module" src="plx/host.js?v=1"></script>
 *   (it takes the #x/<id> routes before the planner's own router sees them; everything else is left to the planner)
 * How a part lives: its element is made once per place and MOVED into the new slot after every planner redraw (same task, before the
 * paint), so timers, canvases, typed text and scroll stay; then update(api) runs. window.OlyPlx is for the shell and the tests. */
import * as C from '../plancore.js?v=6';
import * as ui from '../planui.js?v=8';
import * as X from './plxcore.js?v=1';

const { h, clear, A } = ui, D = document, H = D.documentElement, HERE = new URL('./', import.meta.url);
const DEV = window.PLX_DEV || null;   // dev.html: { manifest, note(type, data) }
const note = (type, data) => { if (DEV && DEV.note) try { DEV.note(type, data); } catch (e) { /* the harness only watches */ } };
const say = (what, id, e) => { console.warn(`Planner part ${id}: ${what}`, e || ''); };

/* ------------------------------------------------------------------ stores, prefs, bus */
let fullSaid = 0;
const S = X.makeStores({ getItem: (k) => localStorage.getItem(k), setItem: (k, v) => localStorage.setItem(k, v) }, {
  warn: (kind, k, e) => { say(kind, k, e); if (kind === 'full' && Date.now() - fullSaid > 20000) { fullSaid = Date.now(); ui.toast('This phone could not save that: storage is full or private mode is on.'); } },
});
const prefsStore = S.store('host', X.normPrefs(null));
let prefs = X.normPrefs(prefsStore.get());
const subs = new Map();
const bus = {
  on(ev, fn) { if (!subs.has(ev)) subs.set(ev, new Set()); const x = { fn }; subs.get(ev).add(x); return () => subs.get(ev).delete(x); },
  emit(ev, data) { for (const x of [...(subs.get(ev) || [])]) { try { x.fn(data); } catch (e) { say(`listener for "${ev}"`, x.id || '?', e); } } note('bus', { ev }); },
};
function busFor(id, signal) {
  return { on(ev, fn) { const off = bus.on(ev, fn); signal.addEventListener('abort', off, { once: true }); return off; }, emit: bus.emit };
}

/* ------------------------------------------------------------------ the parts */
let MODS = [], ready = false;
const code = new Map();      // id -> { p, m, err }
const recs = new Map();      // 'id@slot' -> rec
const broke = new Map();     // id -> why
const HKEY = 'plx.heights'; let heights = {}; try { heights = JSON.parse(localStorage.getItem(HKEY) || '{}') || {}; } catch (e) { heights = {}; }
let hT = 0; const keepHeights = () => { clearTimeout(hT); hT = setTimeout(() => { for (const r of recs.values()) if (r.state === 'on' && r.el.isConnected && r.el.offsetParent) heights[r.key] = r.el.offsetHeight; try { localStorage.setItem(HKEY, JSON.stringify(heights)); } catch (e) { /* only a size */ } }, 900); };

/* a part that freezes the page on opening: noted before its first run, wiped right after. Seen twice in a row = it stays folded until he taps Try again */
const TKEY = 'plx.trying';
const strikes = (() => { try { return JSON.parse(localStorage.getItem(TKEY) || 'null') || {}; } catch (e) { return {}; } })();
const setStrikes = () => { try { if (Object.keys(strikes).length) localStorage.setItem(TKEY, JSON.stringify(strikes)); else localStorage.removeItem(TKEY); } catch (e) { /* private mode: no guard */ } };
const guarded = (id, fn) => { strikes[id] = (strikes[id] || 0) + 1; setStrikes(); try { return fn(); } finally { delete strikes[id]; setStrikes(); } };

function getCode(mod) {
  let c = code.get(mod.id);
  if (!c) {
    c = { m: null, err: null }; code.set(mod.id, c);
    const t0 = performance.now(), url = new URL(mod.src, HERE).href + (c0Retry.has(mod.id) ? (mod.src.includes('?') ? '&' : '?') + 'r=' + c0Retry.get(mod.id) : '');
    c.p = import(url).then((ns) => {
      const m = ns.default; if (!m || typeof m !== 'object') throw new Error('no "export default { ... }"');
      if (m.id !== mod.id) throw new Error(`its id is "${m.id}", the manifest says "${mod.id}"`);
      if (mod.slots.length && typeof m.mount !== 'function') throw new Error('no mount(el, api)');
      c.m = m; note('loaded', { id: mod.id, ms: performance.now() - t0 }); return m;
    }).catch((e) => { c.err = e; throw e; });
    c.p.catch(() => {});
  }
  return c;
}
const c0Retry = new Map();   // a failed import is remembered by the browser under its URL: another try needs another URL

function makeApi(mod, slot, el, signal, path) {
  const api = {
    C, ui, id: mod.id, slot, el, path: path || '', signal,
    store: S.store, bus: busFor(mod.id, signal),
    go, now: ui.now,
    toast: (text, undo, word) => ui.toast(text, undo, word),
    sheet: (o, build) => { const s = typeof o === 'string' ? { title: o, build } : o || {}; ui.sheet(s.title || mod.title, (b) => { try { s.build(b, ui.closeSheet); } catch (e) { say('sheet', mod.id, e); clear(b).appendChild(ui.wcEmpty('This could not be opened. Nothing you saved was touched.')); } }); return ui.closeSheet; },
    close: ui.closeSheet,
    /** a timer that stops by itself when the part goes */
    every(ms, fn) { const t = setInterval(() => run(mod.id, 'timer', fn), ms), off = () => clearInterval(t); signal.addEventListener('abort', off, { once: true }); return off; },
    /** true while a finger drags something: the planner waits with its redraw until false */
    drag(on) { if (on) { if (!A.drag) A.drag = { plx: mod.id }; } else if (A.drag && A.drag.plx === mod.id) { const late = A.drag.late; A.drag = null; if (late) A.render(); } },
    calm: () => H.classList.contains('oly-off') || matchMedia('(prefers-reduced-motion: reduce)').matches,
    dark: () => H.dataset.theme === 'dark',
  };
  return api;
}
/** run a part's own code; a throw (or a rejected promise) folds that part, nothing else */
function run(id, what, fn, onFail) {
  const bad = (e) => { say(what, id, e); note('error', { id, what, e }); if (onFail) onFail(e); };
  try { const r = fn(); if (r && typeof r.then === 'function') return r.then((v) => v, (e) => { bad(e); }); return r; } catch (e) { bad(e); return undefined; }
}

function sorry(id, title, why, again, page) {
  const p = ui.wcPanel({ icon: 'info', title, cls: 'plx-sorry' });
  p.appendChild(h('p', { class: 'wc-meta', text: 'This part stopped. Everything you saved is safe, and the rest of the planner works.' }));
  if (DEV) p.appendChild(h('pre', { class: 'plx-why', text: String((why && why.stack) || why || '') }));
  p.appendChild(h('div', { class: 'wc-btns plx-btns' }, ui.wcBtn('Try again', again, 'soft'), page ? null : ui.wcBtn('Turn it off', () => setOn(id, false), 'ghost')));
  return p;
}
function fail(rec, e) {
  if (rec.state === 'bad') return;
  stop(rec); rec.state = 'bad'; broke.set(rec.mod.id, String((e && e.message) || e)); rec.el.style.minHeight = '';
  clear(rec.el).appendChild(sorry(rec.mod.id, rec.mod.title, e, () => again(rec.mod.id)));
  bus.emit('parts');
}
function stop(rec) {
  if (rec.ac) rec.ac.abort();
  if (rec.state === 'on' || rec.state === 'mounting') { const m = code.get(rec.mod.id) && code.get(rec.mod.id).m; if (m && typeof m.unmount === 'function') { try { m.unmount(rec.api); } catch (e) { say('unmount', rec.mod.id, e); } } }
  if (A.drag && A.drag.plx === rec.mod.id) A.drag = null;
  rec.state = 'off';
}
function again(id) {
  broke.delete(id); delete strikes[id]; setStrikes();
  if (code.get(id) && code.get(id).err) { code.delete(id); c0Retry.set(id, Date.now()); }
  for (const r of [...recs.values()]) if (r.mod.id === id) { stop(r); r.el.remove(); recs.delete(r.key); }
  fill(); if (pageNow && pageNow.id === id) openPage(pageNow.id, pageNow.path, true);
}
function setOn(id, on) {
  const mod = MODS.find((m) => m.id === id); savePrefs(X.toggle(prefs, id, on));
  if (!on) ui.toast(`${mod ? mod.title : id} is off. Its entries stay on this phone.`, () => savePrefs(X.toggle(prefs, id, true)));
}
function savePrefs(p) { prefs = X.normPrefs(p); prefsStore.set(prefs); fill(); bus.emit('parts'); }

function mount(rec) {
  const { mod } = rec, c = getCode(mod); rec.state = 'loading';
  if (heights[rec.key] > 0) rec.el.style.minHeight = heights[rec.key] + 'px';   // its size of last time holds the place, so nothing jumps
  if ((strikes[mod.id] || 0) >= 2) { fail(rec, new Error('The planner did not finish opening twice with this part, so it waits.')); return; }
  const go2 = (m) => {
    if (rec.state !== 'loading') return;
    rec.state = 'mounting'; const t0 = performance.now(), ac = rec.ac = new AbortController(); rec.api = makeApi(mod, rec.slot, rec.el, ac.signal);
    const done = () => { if (rec.state !== 'mounting') return; rec.state = 'on'; rec.el.style.minHeight = ''; keepHeights(); note('mounted', { id: mod.id, slot: rec.slot, ms: performance.now() - t0 }); if (rec.late) { rec.late = false; update(rec); } };
    let r; try { r = guarded(mod.id, () => m.mount(rec.el, rec.api)); } catch (e) { say('mount', mod.id, e); note('error', { id: mod.id, what: 'mount', e }); fail(rec, e); return; }
    if (r && typeof r.then === 'function') r.then(done, (e) => { if (ac.signal.aborted) return; say('mount', mod.id, e); note('error', { id: mod.id, what: 'mount', e }); fail(rec, e); }); else done();
  };
  if (c.m) go2(c.m); else c.p.then(go2, (e) => { if (rec.state === 'loading') { say('load', mod.id, e); note('error', { id: mod.id, what: 'load', e }); fail(rec, e); } });
}
function update(rec) {
  if (rec.state === 'mounting' || rec.state === 'loading') { rec.late = true; return; }
  if (rec.state !== 'on') return;
  if (typing(rec.el)) { rec.late = true; return; }        // he is typing in it: it hears of the change when he leaves the field
  const m = code.get(rec.mod.id).m; if (typeof m.update !== 'function') return;
  const t0 = performance.now(); run(rec.mod.id, 'update', () => m.update(rec.api), (e) => fail(rec, e)); note('updated', { id: rec.mod.id, slot: rec.slot, ms: performance.now() - t0 }); keepHeights();
}
const typing = (el) => { const a = D.activeElement; return !!a && el.contains(a) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && !/^(checkbox|radio|button|range|submit)$/.test(a.type || ''); };

/* ------------------------------------------------------------------ into the slots, after every planner redraw */
let last = null;   // the field he was in and what a move would lose: caret and inner scroll
D.addEventListener('focusin', (e) => { const p = e.target.closest && e.target.closest('.plx-mod'); last = p ? { el: e.target } : null; });
D.addEventListener('focusout', (e) => {
  const p = e.target.closest && e.target.closest('.plx-mod'); if (!p) return;
  const t = e.target; setTimeout(() => { if (t.isConnected && D.activeElement !== t) { if (last && last.el === t) last = null; const r = [...recs.values()].find((x) => x.el === p); if (r && r.late && !typing(r.el)) { r.late = false; update(r); } } }, 0);
});
const scrolls = new WeakMap();
D.addEventListener('scroll', (e) => { const t = e.target; if (t && t.closest && t.closest('.plx-mod')) scrolls.set(t, [t.scrollLeft, t.scrollTop]); }, { capture: true, passive: true });
function settle(el) {     // after a move: inner scroll back where it was, entrances shown finished (they played already), the caret back
  for (const x of el.querySelectorAll('*')) { const s = scrolls.get(x); if (s && (s[0] || s[1])) { x.scrollLeft = s[0]; x.scrollTop = s[1]; } }
  if (el.getAnimations) for (const a of el.getAnimations({ subtree: true })) { try { const t = a.effect.getComputedTiming(); if (Number.isFinite(t.endTime)) a.finish(); } catch (e) { /* an endless one goes on */ } }
  if (last && el.contains(last.el) && D.activeElement !== last.el) { const t = last.el; let c = null; try { c = [t.selectionStart, t.selectionEnd]; } catch (e) { /* not a text field */ } try { t.focus({ preventScroll: true }); if (c && c[0] != null) t.setSelectionRange(c[0], c[1]); } catch (e) { /* gone */ } }
}
function fill() {
  if (!ready) return;
  const used = new Set(), fresh = [];
  for (const slotEl of D.querySelectorAll('[data-plx]')) {
    const slot = slotEl.dataset.plx; if (!X.SLOT_IDS.includes(slot)) continue;
    const want = X.listFor(slot, MODS, prefs).map((mod) => {
      const key = mod.id + '@' + slot; let r = recs.get(key); used.add(key);
      if (!r) { r = { key, mod, slot, state: 'new', el: h('div', { class: 'plx-mod', 'data-mod': mod.id, 'data-at': slot }) }; recs.set(key, r); }
      return r;
    });
    if (slot === 'more-top') { want.push(entry()); }
    want.forEach((r, i) => {
      const at = slotEl.children[i];
      if (at !== r.el) { const was = r.state !== 'new'; slotEl.insertBefore(r.el, at || null); if (was) fresh.push(r); }
      if (r.state === 'new') mount(r);
    });
    while (slotEl.children.length > want.length) slotEl.lastChild.remove();
  }
  for (const r of [...recs.values()]) if (!used.has(r.key) && prefs.off.includes(r.mod.id)) { stop(r); r.el.remove(); recs.delete(r.key); }
  for (const r of fresh) { if (r.own) { r.draw(); continue; } settle(r.el); update(r); }
  if (pageNow) hidePlanner();
}
/* the planner's own row on More: opens the list of parts and the backup */
let entryRec = null;
function entry() {
  if (!entryRec) { entryRec = { own: true, key: 'parts@more-top', state: 'on', mod: { id: 'parts', title: 'Planner parts' }, el: h('div', { class: 'plx-mod', 'data-mod': 'parts' }) };
    entryRec.draw = () => { const on = MODS.filter((m) => !prefs.off.includes(m.id)).length, b = lastBackup(); clear(entryRec.el).appendChild(h('a', { class: 'plx-entry', href: '#x/parts' }, ui.ico('sliders'), h('span', {}, h('b', { text: 'Planner parts' }), h('small', { text: `${on} of ${MODS.length} on · ${b ? 'backup ' + b : 'no backup yet'}` })), ui.ico('chev-r', 'sm'))); };
    entryRec.draw(); bus.on('parts', entryRec.draw); }
  return entryRec;
}
const BKEY = 'plx.backup.at';
function lastBackup() { let t = 0; try { t = Number(localStorage.getItem(BKEY)) || 0; } catch (e) { /* none */ } if (!t) return ''; const n = C.daysBetween(C.dayOf(new Date(t)), ui.now().day); return n <= 0 ? 'today' : n === 1 ? 'yesterday' : `${n} days ago`; }

/* ------------------------------------------------------------------ the full pages: planner.html#x/<id>/<rest> */
let pageNow = null, inApp = 0, backY = 0, plannerGo = null, titleWas = '';
function hidePlanner() { H.dataset.plxPage = pageNow.id; if (H.dataset.pl === 'today') H.dataset.pl = 'page'; const m = D.getElementById('main'); if (m) m.classList.remove('hs'); D.title = `${pageNow.title} · Olympus`; }
function endPage() { if (!pageNow) return; const p = pageNow; pageNow = null; if (p.ac) p.ac.abort(); const m = code.get(p.id) && code.get(p.id).m; if (m && typeof m.closePage === 'function') run(p.id, 'closePage', () => m.closePage(p.api)); if (A.drag && A.drag.plx === p.id) A.drag = null; const t = D.getElementById('thm-btn'), s = D.querySelector('.wc-head [data-theme-slot]'); if (t && s) s.appendChild(t); p.root.remove(); bus.emit('close', { id: p.id }); }
function closePage() { if (!pageNow) return; const slotY = backY; endPage(); delete H.dataset.plxPage; if (titleWas) D.title = titleWas; A.render(); window.scrollTo({ top: slotY, behavior: 'instant' }); }
function openPage(id, path, force) {
  if (!ready) return;
  if (pageNow && pageNow.id === id && pageNow.path === path && !force) return;
  if (!pageNow) { backY = window.scrollY || 0; titleWas = D.title; } const same = pageNow && pageNow.id === id; endPage();
  const mod = MODS.find((m) => m.id === id), own = id === 'parts', title = own ? 'Planner parts' : mod ? mod.title : 'Not here';
  const body = h('div', { class: 'plx-body' }), slot = h('span', { class: 'thm-slot', 'data-plx-theme': '' });
  const root = h('div', { class: 'plx-page' + (same || force ? '' : ' in'), id: 'plxPage', role: 'region', 'aria-label': title },
    h('header', { class: 'plx-head' }, h('button', { type: 'button', class: 'plx-back', 'aria-label': 'Back', onclick: back }, ui.ico('back', 'lg')), h('div', { class: 'plx-ttl' }, h('h1', { text: title }), h('p', { class: 'wc-sub', text: own ? 'What shows where, and your backup' : (mod && mod.line) || '' })), slot), body);
  const ac = new AbortController(); pageNow = { id, path, title, root, ac }; hidePlanner();
  (D.getElementById('main') || D.body).appendChild(root);
  const tb = D.getElementById('thm-btn'); if (tb) slot.appendChild(tb);
  window.scrollTo({ top: 0, behavior: 'instant' }); bus.emit('open', { id, path });
  if (own) { partsPage(body, ac.signal); return; }
  if (!mod) { body.appendChild(ui.wcEmpty('This page is not in the planner on this phone. If it is new, close the app and open it again.', 'Back to Today', () => go('daily'))); return; }
  const mine = pageNow, api = mine.api = makeApi(mod, 'page', body, ac.signal, path), bad = (e) => { if (pageNow !== mine) return; say('page', id, e); note('error', { id, what: 'page', e }); broke.set(id, String((e && e.message) || e)); clear(body).appendChild(sorry(id, title, e, () => again(id), true)); };
  const c = getCode(mod), draw = (m) => { if (pageNow !== mine) return; const t0 = performance.now(); if (typeof m.page !== 'function') { body.appendChild(ui.wcEmpty(`${title} has no page of its own: it lives on your planner.`, 'Back to Today', () => go('daily'))); return; } let r; try { r = guarded(id, () => m.page(body, api)); } catch (e) { bad(e); return; } const ok = () => note('paged', { id, ms: performance.now() - t0 }); if (r && r.then) r.then(ok, bad); else ok(); };
  if (c.m) draw(c.m); else { const w = setTimeout(() => { if (pageNow === mine && !body.firstChild) body.appendChild(h('p', { class: 'wc-meta plx-wait', text: 'Opening…' })); }, 250); c.p.then((m) => { clearTimeout(w); if (pageNow === mine) clear(body); draw(m); }, (e) => { clearTimeout(w); bad(e); }); }
}
function back() { if (inApp > 0) { inApp--; history.back(); } else go('daily'); }
/** go('x/focus') · go('x/focus/now') · go('daily' | 'weekly' | 'goals' | 'tasks' | 'more/habits', { day }) */
function go(to, params) {
  const t = String(to || '').replace(/^#/, ''), x = X.parseX(t);
  if (x) { if (location.hash !== '#' + t) { inApp++; location.hash = '#' + t; } else openPage(x.id, x.path); return; }
  if (pageNow) { endPage(); delete H.dataset.plxPage; inApp = 0; }
  if (plannerGo) plannerGo(t || 'daily', params);
}
/* the planner's own A.go: the same function wherever a part calls it from, set before or after planner.js runs */
plannerGo = typeof A.go === 'function' && A.go.length ? A.go : null;
Object.defineProperty(A, 'go', { configurable: true, enumerable: true, get: () => go, set: (f) => { if (f !== go) plannerGo = f; } });
const first = X.parseX(location.hash);
addEventListener('hashchange', (e) => {
  const x = X.parseX(location.hash);
  if (x) { e.stopImmediatePropagation(); openPage(x.id, x.path); } else if (pageNow) { inApp = Math.max(0, inApp - 1); const r = location.hash; closePage(); if (location.hash !== r) location.hash = r; }
}, true);

/* ------------------------------------------------------------------ Planner parts: on / off, order, backup */
function partsPage(root, signal) {
  const draw = () => {
    clear(root); const f = D.createDocumentFragment();
    if (!MODS.length) f.appendChild(ui.wcEmpty('No parts are installed yet. The planner works without them.'));
    let group = '';
    let panel = null;
    for (const [slot, page, where] of X.SLOTS) {
      const L = X.listFor(slot, MODS, prefs, { all: true }); if (!L.length) continue;
      if (page !== group) { group = page; panel = ui.wcPanel({ title: page, cls: 'plx-set' }); f.appendChild(panel); }
      panel.appendChild(h('p', { class: 'plx-where', text: 'Shown ' + where }));
      panel.appendChild(h('ul', { class: 'plx-rows', 'data-slot': slot }, L.map((m, i) => row(m, slot, i, L.length))));
    }
    const pages = MODS.filter((m) => !m.slots.length);
    if (pages.length) { const p = ui.wcPanel({ title: 'Pages', cls: 'plx-set' }); p.appendChild(h('ul', { class: 'plx-rows' }, pages.map((m) => h('li', { class: 'plx-row' }, name(m))))); f.appendChild(p); }
    if (Object.keys(prefs.order).length || prefs.off.length) f.appendChild(h('div', { class: 'plx-btns' }, ui.wcBtn('Back to the usual order', () => { const was = prefs; savePrefs(X.normPrefs(null)); ui.toast('Everything on, usual order', () => savePrefs(was)); }, 'ghost')));
    f.appendChild(backupPanel()); root.appendChild(f);
  };
  const name = (m) => h(m.page ? 'a' : 'div', { class: 'plx-name', href: m.page ? '#x/' + m.id : null }, h('b', { text: m.title }), h('small', { text: broke.has(m.id) ? 'Stopped. Open the planner page and tap Try again.' : m.line || (m.page ? 'Has its own page' : '') }));
  const refocus = (sel) => { const b = root.querySelector(sel); if (b) b.focus({ preventScroll: true }); };
  const mv = (m, slot, i, d) => { savePrefs(X.moveTo(prefs, slot, MODS, m.id, i + d)); let b = root.querySelector(`[data-slot="${slot}"] [data-id="${m.id}"] [data-mv="${d}"]`); if (b && b.disabled) b = b.parentNode.querySelector('[data-mv]:not([disabled])'); if (b) b.focus({ preventScroll: true }); };
  const row = (m, slot, i, n) => {
    const on = !prefs.off.includes(m.id);
    return h('li', { class: 'plx-row' + (on ? '' : ' off'), 'data-id': m.id }, name(m),
      n > 1 ? h('span', { class: 'plx-mv' }, h('button', { type: 'button', 'data-mv': '-1', disabled: i === 0, 'aria-label': `Move ${m.title} up`, onclick: () => mv(m, slot, i, -1) }, ui.ico('chev-d')), h('button', { type: 'button', 'data-mv': '1', disabled: i === n - 1, 'aria-label': `Move ${m.title} down`, onclick: () => mv(m, slot, i, 1) }, ui.ico('chev-d'))) : null,
      h('button', { type: 'button', class: 'plx-sw', role: 'switch', 'aria-checked': String(on), 'aria-label': m.title, onclick: () => { setOn(m.id, !on); refocus(`[data-slot="${slot}"] [data-id="${m.id}"] .plx-sw`); } }, h('i')));
  };
  const off = bus.on('parts', draw); signal.addEventListener('abort', off, { once: true }); draw();
}
const entriesNow = () => { const out = []; try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (X.backKeyOk(k)) out.push([k, localStorage.getItem(k)]); } } catch (e) { /* private mode */ } return out; };
/** put a set of keys on the phone, all or nothing */
function writeAll(keys) {
  const was = {}; for (const k of Object.keys(keys)) was[k] = localStorage.getItem(k);
  const put = (o) => { for (const k of Object.keys(o)) if (o[k] == null) localStorage.removeItem(k); else localStorage.setItem(k, o[k]); };
  try { put(keys); } catch (e) { try { put(was); } catch (x) { /* what was there fitted before */ } return null; }
  ui.load(); prefs = X.normPrefs(prefsStore.get()); S.changed(null); A.render(); fill(); bus.emit('parts'); bus.emit('restored'); return was;
}
function restore(text) {
  let x; try { x = JSON.parse(text); } catch (e) { return { ok: false, why: 'That file is not a backup (it could not be read).' }; }
  const r = X.readBackup(x); if (!r.ok) return r;
  const was = writeAll(r.keys); if (!was) return { ok: false, why: 'This phone could not store it: storage is full or private mode is on. Nothing was changed.' };
  ui.toast('Backup restored', () => { writeAll(was); ui.toast('Back to how it was'); }); return r;
}
function backupPanel() {
  const E = entriesNow(), n = E.filter(([k]) => k.startsWith(X.PRE) && k !== X.PREFS_KEY).length, kb = Math.max(1, Math.round(E.reduce((a, [, v]) => a + v.length, 0) / 1024)), b = lastBackup();
  const p = ui.wcPanel({ title: 'Backup', icon: 'folder', cls: 'plx-back-up' }), msg = h('p', { class: 'wc-meta', 'aria-live': 'polite' });
  p.appendChild(h('p', { class: 'plx-lead', text: `${A.tasks.length} task${A.tasks.length === 1 ? '' : 's'}, your plan and ${n} part${n === 1 ? '' : 's'} (${kb} KB) live on this phone only. ${b ? `Last backup: ${b}.` : 'You have no backup yet.'}` }));
  const file = h('input', { type: 'file', accept: 'application/json,.json', class: 'vh', tabindex: '-1', 'aria-label': 'Pick a backup file' });
  file.addEventListener('change', async () => {
    const f = file.files && file.files[0]; file.value = ''; if (!f) return; let t = ''; try { t = await f.text(); } catch (e) { msg.textContent = 'That file could not be opened.'; return; }
    let r = null; try { r = X.readBackup(JSON.parse(t)); } catch (e) { r = { ok: false, why: 'That file is not a backup (it could not be read).' }; }
    if (!r.ok) { msg.textContent = r.why + ' Nothing was changed.'; return; }
    ui.sheet('Bring this backup back?', (box) => { box.append(h('p', { class: 'lead', text: `${r.exported ? 'Saved ' + C.dayLong(C.dayOf(new Date(r.exported))) + '. ' : ''}${r.tasks == null ? 'No task list' : r.tasks + ' task' + (r.tasks === 1 ? '' : 's')} and ${r.parts} part${r.parts === 1 ? '' : 's'}. It replaces what is on this phone now (${A.tasks.length} tasks). Undo works right after.` }),
      h('div', { class: 'plx-btns' }, ui.wcBtn('Replace with the backup', () => { ui.closeAll(); const q = restore(t); if (!q.ok) ui.toast(q.why); }), ui.wcBtn('Keep what I have', () => ui.closeAll(), 'ghost'))); });
  });
  p.append(h('div', { class: 'plx-btns' }, ui.wcBtn('Save a backup', () => saveFile()), ui.wcBtn('Bring one back', () => file.click(), 'soft')), file, msg); return p;
}
async function saveFile() {
  const text = JSON.stringify(X.makeBackup(entriesNow(), Date.now())), name = `olympus-planner-all-${ui.now().day}.json`;
  const a = h('a', { href: URL.createObjectURL(new Blob([text], { type: 'application/json' })), download: name }); D.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000);
  try { localStorage.setItem(BKEY, String(Date.now())); } catch (e) { /* only the date */ } bus.emit('parts'); ui.toast('Backup saved to your downloads');
}

/* ------------------------------------------------------------------ errors that come later (a part's own timers and taps) */
const late = new Map();
function blame(e, text) {
  const s = String((e && e.stack) || text || ''); const mod = MODS.find((m) => s.includes('/plx/' + m.src.slice(2).split('?')[0])); if (!mod) return;
  note('error', { id: mod.id, what: 'later', e: e || text }); const L = (late.get(mod.id) || []).filter((t) => Date.now() - t < 10000); L.push(Date.now()); late.set(mod.id, L);
  if (L.length >= 3) { late.delete(mod.id); for (const r of recs.values()) if (r.mod.id === mod.id) fail(r, e || text); }
}
addEventListener('error', (e) => blame(e.error, e.filename)); addEventListener('unhandledrejection', (e) => blame(e.reason));

/* ------------------------------------------------------------------ the clock, other tabs, the theme */
let min = -1, day = ''; const clock = () => { const t = ui.now(); if (t.min !== min) { const m0 = min; min = t.min; if (m0 >= 0) bus.emit('minute', t); } if (t.day !== day) { const d0 = day; day = t.day; if (d0) { bus.emit('day', t); for (const r of recs.values()) if (r.el.isConnected && !r.own) update(r); } } };
clock(); setInterval(() => { if (!D.hidden) clock(); }, 5000);
D.addEventListener('visibilitychange', () => { if (!D.hidden) clock(); bus.emit(D.hidden ? 'hide' : 'show'); });
addEventListener('storage', (e) => { if (e.key === null || (e.key && e.key.startsWith(X.PRE))) { if (e.key === null || e.key === X.PREFS_KEY) { prefs = X.normPrefs(prefsStore.get()); fill(); bus.emit('parts'); } S.changed(e.key); } });
addEventListener('pageshow', (e) => { if (e.persisted) { prefs = X.normPrefs(prefsStore.get()); S.changed(null); fill(); } });
new MutationObserver(() => bus.emit('theme', { dark: H.dataset.theme === 'dark' })).observe(H, { attributes: true, attributeFilter: ['data-theme'] });

/* ------------------------------------------------------------------ start */
if (!D.querySelector('link[data-plx-css]')) D.head.appendChild(h('link', { rel: 'stylesheet', href: new URL('./host.css?v=1', HERE).href, 'data-plx-css': '' }));
const LKEY = 'plx.manifest';
async function manifest() {
  if (DEV && DEV.manifest) return DEV.manifest;
  try { const r = await fetch(new URL('./manifest.json', HERE), { cache: 'no-cache' }); if (!r.ok) throw new Error('HTTP ' + r.status); const j = await r.json(); try { localStorage.setItem(LKEY, JSON.stringify(j)); } catch (e) { /* only for no signal */ } return j; } catch (e) { try { return JSON.parse(localStorage.getItem(LKEY)) || { modules: [] }; } catch (x) { return { modules: [] }; } }
}
const hasSlot = (n) => n.nodeType === 1 && (n.matches('[data-plx]') || n.querySelector('[data-plx]'));
async function start() {
  const man = manifest(); if (D.readyState === 'loading') await new Promise((r) => D.addEventListener('DOMContentLoaded', r, { once: true }));
  const N = X.normManifest(await man); MODS = N.mods; N.bad.forEach((w) => say('left out', w)); note('manifest', N); ready = true;
  /* the planner clears and redraws its view: a new slot is filled in the same task, before anything is painted */
  new MutationObserver((ms) => { if (ms.some((m) => [...m.addedNodes].some(hasSlot))) fill(); else if (pageNow && H.dataset.pl === 'today') hidePlanner(); }).observe(D.getElementById('main') || D.body, { childList: true, subtree: true });
  fill(); if (first) { if (!X.parseX(location.hash)) history.replaceState(null, '', '#x/' + first.id + (first.path ? '/' + encodeURI(first.path) : '')); openPage(first.id, first.path); }
  bus.emit('ready');
  /* the other parts' code warms up when the phone has nothing to do */
  (window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(() => { for (const m of MODS) if (!prefs.off.includes(m.id)) getCode(m); });
}
window.OlyPlx = { go, fill, again, restore, backup: () => X.makeBackup(entriesNow(), Date.now()), bus, store: S.store, setOn, parts: () => MODS.map((m) => ({ ...m, on: !prefs.off.includes(m.id), broke: broke.get(m.id) || '', at: [...recs.values()].filter((r) => r.mod.id === m.id).map((r) => ({ slot: r.slot, state: r.state })) })), page: () => (pageNow ? { id: pageNow.id, path: pageNow.path } : null) };
start();
