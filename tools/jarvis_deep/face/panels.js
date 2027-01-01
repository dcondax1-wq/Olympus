/* What the October panels (renaissance/jarvis-october.js) ask the page for, answered by the mind: the approvals (window.OS), the to-do list (the Planner's key on this device),
 * the computer's numbers, his news and the Kalshi box (files of the copy, face/site.js). The panels themselves are the site's own. Import before them. */
import { makeTask, normTasks } from '../../renaissance/plancore.js';
import './site.js';
const KEY = 'ren.planner.tasks', W = window, arr = (x) => (Array.isArray(x) ? x : []);
const get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* this visit only */ } };
const load = () => { try { return normTasks(arr(JSON.parse(get(KEY) || '[]'))); } catch (e) { return []; } };

export function feedPanels(mind, say) {
  const P = () => { try { return mind.panels() || {}; } catch (e) { return {}; } };
  W.OS = {
    run: async (name) => (name === 'decide_queue' ? { approvals: arr(P().approvals).map((a) => ({ id: a.id, do: a.text })) } : null),
    post: async (name, { id, yes }) => { const a = arr(P().approvals).find((x) => x.id === id); if (!a) return { say: 'That one is gone already.' }; const r = await (yes ? a.yes() : a.no()); return { say: typeof r === 'string' ? r : r === false ? 'I left it alone.' : yes ? 'Done.' : 'Left alone.' }; },
  };
  /* to-do: the mind's list and the list on this device are one. prio 1..4 there, pri 1..4 here; ids of the mind wear "m:" in the task's note */
  const ids = new Map(get('jdeep.todo') ? JSON.parse(get('jdeep.todo')) : []), keep = () => set('jdeep.todo', JSON.stringify([...ids])); let busy = false;
  function pull() {
    const L = arr(P().todo); if (!L.length && !ids.size) return; const T = load(), by = new Map(T.map((t) => [t.id, t])); busy = true;
    for (const x of L) { let t = by.get(ids.get(x.id)); if (!t) { if (x.done) continue; t = makeTask({ text: x.text, due: x.due || '', prio: x.pri || 3, ...(x.due ? {} : { status: 'today' }) }, Date.now()); if (!t) continue; T.push(t); ids.set(x.id, t.id); } else if (x.done && !t.done) { t.done = true; t.doneAt = Date.now(); } }
    set(KEY, JSON.stringify(T)); keep(); busy = false; dispatchEvent(Object.assign(new Event('storage'), { key: KEY }));
  }
  async function push() {
    if (busy) return; const T = load(), back = new Map([...ids].map(([a, b]) => [b, a])), L = new Map(arr(P().todo).map((x) => [x.id, x]));
    for (const t of T) { const id = back.get(t.id), x = id && L.get(id); if (x && t.done && !x.done && x.set) { try { await x.set(true); } catch (e) { say('That tick is on this device only.'); } } else if (!id && !t.done && mind.addTodo) { try { const r = await mind.addTodo(t.text, { due: t.due, pri: t.prio }); const n = (r && r.id) || (arr(P().todo).find((y) => y.text === t.text) || {}).id; if (n) { ids.set(n, t.id); keep(); } } catch (e) { /* it stays on this device */ } } }
  }
  const core = () => { const c = arr(P().core); if (!c.length || !W.JSTATS) return; const s = { on: true }; for (const x of c) if (/^(cpu|ram|disk|battery)$/.test(x.k)) s[x.k] = x.v; if (Object.keys(s).length > 1) W.JSTATS(s); };
  const refresh = () => { pull(); core(); dispatchEvent(new Event('olympus:os')); }; refresh();
  return { refresh, push };
}
