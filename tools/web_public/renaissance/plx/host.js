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
const scrolls = new Map();
D.addEventListener('scroll', (e) => { const t = e.target; if (t && t.closest && t.closest('.plx-mod')) { if (t.scrollLeft || t.scrollTop) scrolls.set(t, [t.scrollLeft, t.scrollTop]); else scrolls.delete(t); } }, { capture: true, passive: true });
function settle(el) {     // after a move: inner scroll back where it was, entrances shown finished (they played already), the caret back
  for (const [x, s] of scrolls) if (!x.isConnected) scrolls.delete(x); else if (el.contains(x)) { x.scrollLeft = s[0]; x.scrollTop = s[1]; }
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
    entryRec.draw = () => { const on = MODS.filter((m) => !prefs.off.includes(m.id)).length, b = lastBackup(), fresh = news().length; clear(entryRec.el).appendChild(h('a', { class: 'plx-entry', href: '#x/parts' }, ui.ico('sliders'), h('span', {}, h('b', { text: 'Planner parts' }), h('small', { text: `${on} of ${MODS.length} on · ${b ? 'backup ' + b : 'no backup yet'}` })), fresh ? ui.wcChip(fresh + ' new', 'blue') : null, ui.ico('chev-r', 'sm'))); };
    entryRec.draw(); bus.on('parts', entryRec.draw); }
  return entryRec;
}
const news = () => (prefs.seen ? MODS.filter((m) => !prefs.seen.includes(m.id)) : MODS);
const BKEY = 'plx.backup.at';
function lastBackup() { let t = 0; try { t = Number(localStorage.getItem(BKEY)) || 0; } catch (e) { /* none */ } if (!t) return ''; const n = C.daysBetween(C.dayOf(new Date(t)), ui.now().day); return n <= 0 ? 'today' : n === 1 ? 'yesterday' : `${n} days ago`; }

/* ------------------------------------------------------------------ the full pages: planner.html#x/<id>/<rest> */
let pageNow = null, cold = false, inApp = 0, backY = 0, plannerGo = null, titleWas = '';
function hidePlanner() {
  if (!X.parseX(location.hash)) {     // the planner wrote its own address: at its start (it does not know #x/ pages) that is put right; later it means it went somewhere itself
    if (cold) { cold = false; history.replaceState(null, '', '#x/' + pageNow.id + (pageNow.path ? '/' + encodeURI(pageNow.path) : '')); } else { endPage(); delete H.dataset.plxPage; A.render(); return; }
  }
  H.dataset.plxPage = pageNow.id; if (H.dataset.pl === 'today') H.dataset.pl = 'page'; const m = D.getElementById('main'); if (m) m.classList.remove('hs'); D.title = `${pageNow.title} · Olympus`; }
function endPage() { if (!pageNow) return; const p = pageNow; pageNow = null; if (p.ac) p.ac.abort(); const m = code.get(p.id) && code.get(p.id).m; if (m && typeof m.closePage === 'function') run(p.id, 'closePage', () => m.closePage(p.api)); if (A.drag && A.drag.plx === p.id) A.drag = null; const t = D.getElementById('thm-btn'), s = D.querySelector('.wc-head [data-theme-slot]'); if (t && s) s.appendChild(t); p.root.remove(); bus.emit('close', { id: p.id }); }
function closePage() { if (!pageNow) return; const slotY = backY; endPage(); delete H.dataset.plxPage; if (titleWas) D.title = titleWas; A.render(); window.scrollTo({ top: slotY, behavior: 'instant' }); }
function openPage(id, path, force) {
  if (!ready) return;
  if (pageNow && pageNow.id === id && pageNow.path === path && !force) return;
  if (!pageNow) { backY = window.scrollY || 0; titleWas = D.title; } const same = pageNow && pageNow.id === id; endPage();
  const mod = MODS.find((m) => m.id === id), own = id === 'parts', title = own ? 'Planner parts' : mod ? mod.title : 'Not here';
  const body = h('div', { class: 'plx-body' }), slot = h('span', { class: 'thm-slot', 'data-plx-theme': '' });
  const root = h('div', { class: 'plx-page' + (same || force ? '' : ' in'), id: 'plxPage', role: 'region', 'aria-label': title },
    h('header', { class: 'plx-head' }, h('button', { type: 'button', class: 'plx-back', 'aria-label': 'Back', onclick: back }, ui.ico('back', 'lg')), h('div', { class: 'plx-ttl' }, h('h1', { text: title }), h('p', { class: 'wc-sub', text: own ? 'What is on, and your backup' : (mod && mod.line) || '' })), slot), body);
  const ac = new AbortController(); pageNow = { id, path, title, root, ac };
  if (!X.parseX(location.hash)) history.replaceState(null, '', '#x/' + id + (path ? '/' + encodeURI(path) : ''));
  hidePlanner();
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
  const isNew = new Set(news().map((m) => m.id)); let sorting = false;
  const draw = () => {
    clear(root); const f = D.createDocumentFragment();
    if (!MODS.length) f.appendChild(ui.wcEmpty('No parts are installed yet. The planner works without them.'));
    else {
      const p = ui.wcPanel({ title: 'Parts', side: `${MODS.filter((m) => !prefs.off.includes(m.id)).length} of ${MODS.length} on`, cls: 'plx-set' });
      p.appendChild(h('ul', { class: 'plx-rows', 'data-list': 'parts' }, MODS.slice().sort((x, y) => x.order - y.order || x.id.localeCompare(y.id)).map(row))); f.appendChild(p);
      const many = X.SLOTS.filter(([slot]) => X.listFor(slot, MODS, prefs).length > 1);
      if (many.length) {
        const d = h('details', { class: 'wc-panel plx-sort', open: sorting }, h('summary', {}, h('b', { text: 'Change the order' }), ui.ico('chev-d')), many.map(([slot, page, where]) => { const L = X.listFor(slot, MODS, prefs); return [h('p', { class: 'plx-where', text: `${page}, ${where}` }), h('ol', { class: 'plx-rows', 'data-slot': slot }, L.map((m, i) => sortRow(m, slot, i, L)))]; }));
        d.addEventListener('toggle', () => { sorting = d.open; }); f.appendChild(d);
      }
      if (Object.keys(prefs.order).length || prefs.off.length) f.appendChild(h('div', { class: 'plx-btns' }, ui.wcBtn('Everything on, usual order', () => { const was = prefs; savePrefs({ seen: prefs.seen }); ui.toast('Everything on, usual order', () => savePrefs(was)); }, 'ghost')));
    }
    const bk = h('div'); f.appendChild(bk); backupPanel(bk); root.appendChild(f);
  };
  const placeOf = (m) => { const L = [...new Set(X.SLOTS.filter((s) => m.slots.includes(s[0])).map((s) => s[1]))]; return L.length ? L.join(' and ') : 'Its own page'; };
  const row = (m) => {
    const on = !prefs.off.includes(m.id), sub = broke.has(m.id) && on ? 'It stopped. Turn it off and on to try again.' : m.line || placeOf(m);
    return h('li', { class: 'plx-row' + (on ? '' : ' off'), 'data-id': m.id },
      h(m.page && on ? 'a' : 'div', { class: 'plx-name', href: m.page && on ? '#x/' + m.id : null }, h('span', { class: 'plx-t' }, h('b', { text: m.title }), isNew.has(m.id) ? ui.wcChip('New', 'blue') : null), h('small', { text: sub })),
      h('button', { type: 'button', class: 'plx-sw', role: 'switch', 'aria-checked': String(on), 'aria-label': m.title, onclick: () => { if (!on && broke.has(m.id)) { broke.delete(m.id); if (code.get(m.id) && code.get(m.id).err) { code.delete(m.id); c0Retry.set(m.id, Date.now()); } } setOn(m.id, !on); const b = root.querySelector(`[data-list] [data-id="${m.id}"] .plx-sw`); if (b) b.focus({ preventScroll: true }); } }, h('i')));
  };
  const mv = (m, slot, i, d) => { sorting = true; savePrefs(X.moveTo(prefs, slot, MODS, m.id, X.listFor(slot, MODS, prefs, { all: true }).findIndex((x) => x.id === X.listFor(slot, MODS, prefs)[i + d].id))); let b = root.querySelector(`[data-slot="${slot}"] [data-id="${m.id}"] [data-mv="${d}"]`); if (b && b.disabled) b = b.parentNode.querySelector('[data-mv]:not([disabled])'); if (b) b.focus({ preventScroll: true }); };
  const sortRow = (m, slot, i, L) => h('li', { class: 'plx-row', 'data-id': m.id }, h('div', { class: 'plx-name' }, h('b', { text: m.title })), h('span', { class: 'plx-mv' }, h('button', { type: 'button', 'data-mv': '-1', disabled: i === 0, 'aria-label': `Move ${m.title} up`, onclick: () => mv(m, slot, i, -1) }, ui.ico('chev-d')), h('button', { type: 'button', 'data-mv': '1', disabled: i === L.length - 1, 'aria-label': `Move ${m.title} down`, onclick: () => mv(m, slot, i, 1) }, ui.ico('chev-d'))));
  draw(); const off = bus.on('parts', draw); signal.addEventListener('abort', off, { once: true });
  if (isNew.size) { prefs = { ...prefs, seen: MODS.map((m) => m.id) }; prefsStore.set(prefs); if (entryRec) entryRec.draw(); }
}
const entriesNow = () => { const out = []; try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (X.backKeyOk(k)) out.push([k, localStorage.getItem(k)]); } } catch (e) { /* private mode */ } return out; };
/** put a set of keys on the phone, all or nothing */
function writeAll(keys) {
  const was = {}; for (const k of Object.keys(keys)) was[k] = localStorage.getItem(k);
  const put = (o) => { for (const k of Object.keys(o)) if (o[k] == null) localStorage.removeItem(k); else localStorage.setItem(k, o[k]); };
  try { put(keys); } catch (e) { try { put(was); } catch (x) { /* what was there fitted before */ } return null; }
  ui.load(); prefs = X.normPrefs(prefsStore.get()); S.changed(null); A.render(); fill(); bus.emit('parts'); bus.emit('restored'); return was;
}
const nowKeys = () => Object.fromEntries(entriesNow());
function restore(text, missing) {
  let x = text; if (typeof text === 'string') { try { x = JSON.parse(text); } catch (e) { return { ok: false, why: 'That file is not a backup (it could not be read).' }; } }
  const r = X.readBackup(x); if (!r.ok) return r;
  const was = writeAll(missing ? X.onlyMissing(r.keys, nowKeys()) || {} : r.keys); if (!was) return { ok: false, why: 'This phone could not store it: storage is full or private mode is on. Nothing was changed.' };
  ui.toast(missing ? 'The missing tasks are back' : 'Backup restored', () => { writeAll(was); ui.toast('Back to how it was'); }); return r;
}
/** the question before anything is replaced: what comes back, what would go */
function askRestore(x, when) {
  const r = X.readBackup(x); if (!r.ok) return r.why; const d = X.compare(r.keys, nowKeys()), n = (k) => `${k} task${k === 1 ? '' : 's'}`;
  const names = (L, word) => (L.length ? h('details', { class: 'plx-names' }, h('summary', { text: `${n(L.length)} ${word}` }), h('ul', {}, L.slice(0, 40).map((t) => h('li', { text: t.text })), L.length > 40 ? h('li', { text: `and ${L.length - 40} more` }) : null)) : null);
  const run2 = (m) => { ui.closeAll(); const q = restore(x, m); if (!q.ok) ui.toast(q.why); };
  ui.sheet('Bring this back?', (box) => { box.append(...[h('p', { class: 'lead', text: `${when || (r.exported ? 'Saved ' + C.dayLong(C.dayOf(new Date(r.exported))) : 'A backup')}: ${r.tasks == null ? 'no task list' : n(r.tasks)}${r.parts ? ` and what ${r.parts} part${r.parts === 1 ? '' : 's'} saved` : ''}.` }),
    names(d.back, 'would come back'), names(d.leave, 'on this phone would go'), d.changed ? h('p', { class: 'wc-meta', text: `${n(d.changed)} would change back to how ${d.changed === 1 ? 'it was' : 'they were'}.` }) : null, !d.back.length && !d.leave.length && !d.changed && r.tasks != null ? h('p', { class: 'wc-meta', text: 'Your tasks are the same as now.' }) : null,
    h('div', { class: 'plx-btns' }, d.back.length ? ui.wcBtn('Only add the missing tasks', () => run2(true)) : null, ui.wcBtn('Replace everything', () => run2(false), d.back.length ? 'soft' : ''), ui.wcBtn('Leave it', () => ui.closeAll(), 'ghost')), h('p', { class: 'wc-meta plx-after', text: 'Undo works right after.' })].filter(Boolean)); });
  return '';
}
function backupPanel(root) {
  const E = entriesNow(), n = E.filter(([k]) => k.startsWith(X.PRE) && k !== X.PREFS_KEY).length, kb = Math.max(1, Math.round(E.reduce((a, [, v]) => a + v.length, 0) / 1024)), b = lastBackup();
  const p = ui.wcPanel({ title: 'Backup', icon: 'folder', cls: 'plx-back-up' }), msg = h('p', { class: 'wc-meta plx-msg', 'aria-live': 'polite' });
  p.appendChild(h('p', { class: 'plx-lead', text: `${A.tasks.length} task${A.tasks.length === 1 ? '' : 's'} and your plan${n ? `, plus what ${n} part${n === 1 ? '' : 's'} saved` : ''} (${kb} KB) live on this phone only. ${b ? `Last file saved ${b}.` : 'Save a file now: if the phone is lost, that file is your planner.'}` }));
  const file = h('input', { type: 'file', accept: 'application/json,.json', class: 'vh', tabindex: '-1', 'aria-label': 'Pick a backup file' });
  file.addEventListener('change', async () => { const f = file.files && file.files[0]; file.value = ''; if (!f) return; let x; try { x = JSON.parse(await f.text()); } catch (e) { msg.textContent = 'That file is not a backup (it could not be read). Nothing was changed.'; return; } const why = askRestore(x); msg.textContent = why ? why + ' Nothing was changed.' : ''; });
  p.append(h('div', { class: 'plx-btns' }, ui.wcBtn('Save a backup file', () => saveFile()), ui.wcBtn('Open one', () => file.click(), 'soft')), file, msg); clear(root).appendChild(p);
  snaps().then((M) => M.list()).then((L) => {
    if (!L.length || !p.isConnected) return; const T = ui.now().day;
    p.appendChild(h('details', { class: 'plx-days' }, h('summary', {}, h('span', {}, h('b', { text: 'Go back to a day' }), h('small', { text: `A copy is kept each day you open the planner. ${L.length} so far, 14 at most` })), ui.ico('chev-d')),
      h('ul', { class: 'plx-rows' }, L.map((s) => h('li', { class: 'plx-row' }, h('button', { type: 'button', class: 'plx-day', onclick: () => { const why = askRestore(s.data, `${C.dayWord(s.day, T)}, ${C.fmtTime(C.toHm(C.nowOf(new Date(s.at)).min))}`); if (why) ui.toast(why); } }, h('b', { text: C.dayWord(s.day, T) }), h('small', { text: `${s.tasks} task${s.tasks === 1 ? '' : 's'}` })))))));
  }).catch(() => {});
}
const snaps = () => import('./snaps.js?v=1');
async function saveFile() {
  const text = JSON.stringify(X.makeBackup(entriesNow(), Date.now())), name = `olympus-planner-all-${ui.now().day}.json`, done = () => { try { localStorage.setItem(BKEY, String(Date.now())); } catch (e) { /* only the date */ } bus.emit('parts'); ui.toast('Backup saved'); };
  /* the iPhone: its own share sheet (Save to Files, AirDrop to the computer); elsewhere a download */
  try { const f = new File([text], name, { type: 'application/json' }); if (matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); done(); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  const a = h('a', { href: URL.createObjectURL(new Blob([text], { type: 'application/json' })), download: name }); D.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000); done();
}
addEventListener('keydown', (e) => { if (e.key === 'Escape' && pageNow && !e.defaultPrevented && !D.querySelector('dialog[open]') && !typing(pageNow.root)) back(); });

/* ------------------------------------------------------------------ errors that come later (a part's own timers and taps) */
const late = new Map();
function blame(e, text) {
  const s = String((e && e.stack) || text || ''); const mod = MODS.find((m) => new RegExp('/plx/' + m.src.slice(2).split('.js')[0] + '[-.][a-z.-]*js').test(s)); if (!mod) return;   // its own file or one it brought (focus-sound.js)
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
  fill(); if (first) { cold = !window.PLANNER; openPage(first.id, first.path); }
  bus.emit('ready');
  /* the other parts' code warms up when the phone has nothing to do */
  (window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(() => { for (const m of MODS) if (!prefs.off.includes(m.id)) getCode(m); snaps().then((M) => M.keep(ui.now().day, () => X.makeBackup(entriesNow(), Date.now()))).catch(() => {}); });
}
window.OlyPlx = { go, fill, again, restore, backup: () => X.makeBackup(entriesNow(), Date.now()), bus, store: S.store, setOn, parts: () => MODS.map((m) => ({ ...m, on: !prefs.off.includes(m.id), broke: broke.get(m.id) || '', at: [...recs.values()].filter((r) => r.mod.id === m.id).map((r) => ({ slot: r.slot, state: r.state })) })), page: () => (pageNow ? { id: pageNow.id, path: pageNow.path } : null) };
start();
