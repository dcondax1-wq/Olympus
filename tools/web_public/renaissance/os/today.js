/* Today: what matters now, one search, projects, the weekly tidy-up. mount(el, OS).
   The Planner keeps its list in this browser ('ren.planner.tasks'); sync() makes it and Olympus' own records one list, in both directions. */
import * as PC from '../plancore.js?v=7';
import { button, line } from './parts.js?v=1';

export const box = (tag, title, ...kids) => { const n = document.createElement(tag); if (title) { const t = document.createElement(tag === 'details' ? 'summary' : 'h2'); t.textContent = title; if (tag === 'details') t.style.cssText = 'cursor:pointer;padding:12px 0;font-weight:500'; n.append(t); } n.append(...kids.flat().filter(Boolean)); return n; };
export const p = (text) => { const n = document.createElement('p'); n.textContent = text; n.className = 'none'; return n; };
export const field = (label, hint, name, go) => {
  const f = document.createElement('form'), i = document.createElement('input'), b = document.createElement('button'); f.className = 'ask'; f.style.marginBottom = '16px'; i.placeholder = hint; i.setAttribute('aria-label', label); b.className = 'btn main'; b.textContent = name;
  f.onsubmit = async (e) => { e.preventDefault(); if (!i.value.trim()) return i.focus(); b.disabled = true; await go(i.value.trim()); b.disabled = false; }; f.append(i, b); return f;
};
const open = (i, text = 'Open') => { const a = document.createElement('a'); a.className = 'btn'; a.href = i.open || i.url; a.textContent = text; a.style.cssText = 'display:inline-flex;align-items:center;color:inherit;text-decoration:none'; a.setAttribute('aria-label', `${text}: ${i.title || i.name}`); return a; };
const named = (b, label) => { b.setAttribute('aria-label', label); return b; }, join = (...x) => x.filter(Boolean).join(' · ');

const KEY = 'ren.planner.tasks', HAD = 'olympus.core.had';
const read = (k) => { try { const v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
let turn = Promise.resolve();          // one after the other: two at once put an old day back
export const sync = (OS) => (turn = turn.then(() => both(OS), () => both(OS)));
async function both(OS) {
  const raw = read(KEY).map((t) => (t && typeof t === 'object' ? t : { text: String(t) })), r = await OS.run('tasks_sync', { tasks: raw.map(({ history, checklist, block, recur, deps, ...t }) => t), had: read(HAD) }); if (!r.ok) return r;
  if (Object.keys(r.named || {}).length) localStorage.setItem(KEY, JSON.stringify(read(KEY).map((t, i) => { const o = t && typeof t === 'object' ? t : { text: String(t) }; return !o.id && r.named[i] && o.text === (raw[i] || {}).text ? { ...o, id: r.named[i] } : t; })));      // an old list without ids gets them once
  if (r.change.length || r.remove.length) {
    const now = Date.now(), today = PC.dayOf(new Date()), list = PC.normTasks(read(KEY)).filter((t) => !r.remove.includes(t.id));      // read again: the Planner may have saved while we asked
    for (const c of r.change) {
      const t = list.find((x) => x.id === c.id);
      if (!t) { if (c.new) list.push(PC.normTask({ id: c.id, text: c.text, due: c.due, time: c.time, dept: c.dept, note: c.note, created: now, status: c.due ? '' : 'inbox' })); continue; }
      t.text = c.text; t.due = c.due; t.time = c.time; if (c.done && !t.done) PC.complete(list, t.id, now, today); else if (!c.done && t.done) PC.reopen(list, t.id, now);
    }
    localStorage.setItem(KEY, JSON.stringify(list));
  }
  localStorage.setItem(HAD, JSON.stringify(r.have)); return r;
}

export function mount(el, OS) {
  const out = box('section'), main = box('section', '', p('One moment.')); out.setAttribute('aria-live', 'polite');
  const run = async (tool, args, then) => { const r = await OS.run(tool, args); out.replaceChildren(p(r.say)); if (r.ok) await then(r); };
  const list = (items, draw, none) => (items.length ? items.map(draw) : [p(none)]);
  const task = (i) => line(i.title, join({ first: 'First', later: 'Can wait' }[i.order], i.late && 'Late', i.when, i.next, i.client), i.kind === 'task' ? named(button('Done', () => run('task_done', { task: i.id }, draw)), `Done: ${i.title}`) : open(i));
  const ready = (x) => named(button('Get ready', () => run('project_ready', { project: x.id }, (r) => { out.replaceChildren(box('section', r.project.title, p(r.say), list(r.tasks, task, 'No open tasks.'), (r.project.links || []).map((l) => line(l.name, l.url, open(l))), r.project.folder && line('Folder', r.project.folder)),
    ...(r.decisions.length ? [box('section', 'Decided', r.decisions.map((d) => line(d.title, d.why)))] : []), ...(r.files.length ? [box('section', 'Newest files', r.files.map((f) => line(f.title, f.when)))] : [])); out.scrollIntoView({ block: 'nearest' }); })), `Get me ready for ${x.title}`);
  async function draw() {
    const s = await sync(OS).catch(() => ({ ok: false, say: 'The Planner list could not be read.' })), r = await OS.run('today'); if (!r.ok) return main.replaceChildren(p(r.say));
    const left = box('section', 'Now', p(r.say), !s.ok && p(s.say), r.items.map(task), r.later.length && box('details', `Later (${r.later.length})`, r.later.map(task))), right = box('section', 'On the calendar', list(r.events, task, 'No meetings today.'));
    right.append(box('section', 'Trading', list(r.trading, (t) => line(t.title, { old: 'Old news', look: 'Needs a look' }[t.state]), 'No word from the trading files.')), box('section', 'Projects', list(r.projects, (x) => line(x.title, x.next ? `Next: ${x.next}` : 'No next step yet', ready(x)), 'No projects yet. Say "new project" and its name.')));
    left.className = right.className = 'col'; const two = box('div', '', left, right); two.className = 'body'; two.style.padding = '34px 0 0'; main.replaceChildren(two);
  }
  el.replaceChildren(field('Search everything', 'Find a person, project, task or page', 'Search', (q) => run('find_all', { q }, (r) => out.append(...r.items.map((i) => line(i.title, join(i.kind, i.client, i.source, i.date), open(i)))))),
    button('Weekly tidy-up', () => run('week_tidy', {}, (r) => out.append(...r.items.map((i) => line(`${i.title} (${i.count})`, `${i.items.join(', ')}. ${i.fix}`))))), out, main); return draw();
}
