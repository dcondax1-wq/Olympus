/* What the October panels (renaissance/jarvis-october.js) ask the page for, answered by the mind: the approvals (window.OS), the to-do list (the Planner's key on this device),
 * the computer's numbers, his news and the Kalshi box (files of the copy, face/site.js). The panels themselves are the site's own. Import before them. */
import { makeTask, normTasks } from '../../renaissance/plancore.js';
import './site.js';
const KEY = 'ren.planner.tasks', W = window, arr = (x) => (Array.isArray(x) ? x : []);
const get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* this visit only */ } };
const load = () => { try { return normTasks(arr(JSON.parse(get(KEY) || '[]'))); } catch (e) { return []; } };

export function feedPanels(mind, say, hands) {
  const H = () => { const h = hands && hands(), no = get('jdeep.nohands') === '1'; return h && h.button && !no ? [{ id: 'hands', text: `${h.button.replace(/[.?]$/, '')}?`, yes: () => h.install().then(() => h.note || true), no: () => { set('jdeep.nohands', '1'); return 'As you like. It stays in Settings.'; } }] : []; };
  const P = () => { let p; try { p = mind.panels() || {}; } catch (e) { p = {}; } const h = hands && hands(); return { ...p, ...(h && h.core ? { core: h.core } : {}), approvals: [...arr(p.approvals), ...H()] }; }, more = (t, x) => { const p = P(), f = p.addTodo || mind.addTodo; return f ? f(t, x) : null; };
  W.OS = {
    run: async (name) => (name === 'decide_queue' ? { approvals: arr(P().approvals).map((a) => ({ id: a.id, do: a.text })) } : null),
    post: async (name, { id, yes }) => { const a = arr(P().approvals).find((x) => x.id === id); if (!a) return { say: 'That one is gone already.' }; const r = await (yes ? a.yes() : a.no()); return { say: typeof r === 'string' ? r : r && typeof r.text === 'string' ? r.text.replace(/\*\*/g, '') : r === false ? 'I left it alone.' : yes ? 'Done.' : 'Left alone.' }; },
  };
  /* to-do: the mind's list and the list on this device are one. prio 1..4 there, pri 1..4 here; ids of the mind wear "m:" in the task's note */
  const ids = new Map(get('jdeep.todo') ? JSON.parse(get('jdeep.todo')) : []), keep = () => set('jdeep.todo', JSON.stringify([...ids])); let busy = false, adding = false;
  function pull() {
    if (adding) return; const L = arr(P().todo); if (!L.length && !ids.size) return; const T = load(), by = new Map(T.map((t) => [t.id, t])); busy = true;
    for (const x of L) { let t = by.get(ids.get(x.id)); if (!t) { if (x.done) continue; t = makeTask({ text: x.text, due: x.due || '', prio: x.pri || 3, ...(x.due ? {} : { status: 'today' }) }, Date.now()); if (!t) continue; T.push(t); ids.set(x.id, t.id); } else if (x.done && !t.done) { t.done = true; t.doneAt = Date.now(); } }
    set(KEY, JSON.stringify(T)); keep(); busy = false; dispatchEvent(Object.assign(new Event('storage'), { key: KEY }));
  }
  async function push() {
    if (busy) return; const T = load(), back = new Map([...ids].map(([a, b]) => [b, a])), L = new Map(arr(P().todo).map((x) => [x.id, x]));
    for (const t of T) { const id = back.get(t.id), x = id && L.get(id); if (x && t.done && !x.done && x.set) { try { await x.set(true); } catch (e) { say('That tick is on this device only.'); } } else if (!id && !t.done) { adding = true; try { const r = await more(t.text, { due: t.due, pri: t.prio }); const n = (r && r.id) || (arr(P().todo).find((y) => y.text === t.text) || {}).id; if (n) { ids.set(n, t.id); keep(); } } catch (e) { /* it stays on this device */ } adding = false; } }
  }
  /* SYSTEM CORE: the computer's numbers when the hands have them, else what he runs on here, in the same four bars */
  const ME = []; let busyCore = false; function core() {
    const c = arr(P().core).filter((x) => x && x.k), pc = c.filter((x) => /^(cpu|ram|disk|battery)$/.test(x.k)), sc = document.querySelector('#oct .sc'); if (pc.length && W.JSTATS && !busyCore) { const s = { on: true }; for (const x of pc) s[x.k] = x.v; busyCore = true; try { W.JSTATS(s); } finally { busyCore = false; } } /* JSTATS tells everybody, this panel too: once is enough */ const live = pc.length || (W.JSTATS_LAST && W.JSTATS_LAST.on); if (!sc || live || !c.length) { for (const r of ME) { r.style.display = 'none'; } if (ME.length && sc) for (const o of sc.querySelectorAll('.ba:not([data-me])')) o.style.display = ''; return; }
    const old = [...sc.querySelectorAll('.ba:not([data-me])')]; if (!old.length) return; for (const o of old) o.style.display = 'none'; if (!ME.length) for (const o of old) { const r = o.cloneNode(true); r.style.display = ''; r.dataset.me = '1'; r.dataset.h = ''; sc.insertBefore(r, sc.querySelector('.k1')); ME.push(r); } ME[0].style.marginTop = '8px';
    ME.forEach((r, i) => { const x = c[i]; r.style.display = x ? '' : 'none'; if (!x) return; const v = Math.max(0, Math.min(100, Math.round(+x.v || 0))); r.classList.toggle('no', !v); r.firstChild.textContent = String(x.k).toUpperCase(); r.querySelector('b').style.setProperty('--v', v); r.lastChild.textContent = x.t != null ? x.t : v + '%'; r.setAttribute('aria-label', `${x.k}: ${r.lastChild.textContent}`); }); sc.title = 'What I run on here';
  }
  addEventListener('jarvis:stats', core);
  const refresh = () => { pull(); core(); dispatchEvent(new Event('olympus:os')); }; refresh();
  return { refresh, push };
}
