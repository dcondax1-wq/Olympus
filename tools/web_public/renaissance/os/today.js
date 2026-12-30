/* Today: what matters now, one search, projects, the weekly tidy-up. mount(el, api), api = { get(path), run(tool, args) }.
   The Planner keeps its list in this browser ('ren.planner.tasks'); sync() makes it and Olympus' own records one list, in both directions. */
import * as PC from '../plancore.js?v=7';

export const h = (tag, props = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (v != null && v !== false) n.setAttribute(k, v === true ? '' : v);
  n.append(...kids.flat().filter((x) => x != null && x !== false)); return n;
};
export const CSS = `.org{display:grid;gap:22px;font-size:16px;line-height:1.45}.org h2{font-size:19px;margin:0 0 6px;font-weight:650}.org p{margin:0}.org ul{list-style:none;margin:0;padding:0}
.org li{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid color-mix(in srgb,currentColor 16%,transparent)}.org li>div{flex:1;min-width:0;overflow-wrap:anywhere}.org small{display:block;font-size:15px;opacity:.74}
.org button,.org .go{font:inherit;color:inherit;background:none;border:1px solid color-mix(in srgb,currentColor 34%,transparent);border-radius:10px;min-height:44px;padding:8px 14px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}
.org button:hover,.org .go:hover{background:color-mix(in srgb,currentColor 9%,transparent)}.org :focus-visible{outline:2px solid currentColor;outline-offset:2px}.org button:disabled{opacity:.5;cursor:default}.org button.link{border:0;padding:0;min-height:44px;text-align:left;text-decoration:underline;text-underline-offset:4px}
.org form{display:flex;gap:10px;flex-wrap:wrap}.org input{font:inherit;color:inherit;background:none;border:1px solid color-mix(in srgb,currentColor 34%,transparent);border-radius:10px;min-height:44px;padding:0 14px;flex:1 1 200px;min-width:0}.org .late{font-weight:650}
.org summary{cursor:pointer;min-height:44px;display:flex;align-items:center}.org .row{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}.org .two{display:grid;gap:22px}@media(min-width:900px){.org .two{grid-template-columns:1fr 1fr}}`;

const KEY = 'ren.planner.tasks', HAD = 'olympus.core.had';
const read = (k) => { try { const v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
export async function sync(api) {
  const r = await api.run('tasks_sync', { tasks: read(KEY).map(({ id, text, done, due, time, dept, stage, note }) => ({ id, text, done, due, time, dept, stage, note })), had: read(HAD) }); if (!r.ok) return r;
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

export function mount(el, api) {
  const out = h('div', { 'aria-live': 'polite' }), main = h('div', { class: 'org' }), root = h('div', { class: 'org' }, h('style', {}, CSS)); el.replaceChildren(root);
  const list = (items, draw, none) => (items.length ? h('ul', {}, items.map(draw)) : h('p', {}, none));
  const line = (title, sub, ...side) => h('li', {}, h('div', {}, title, sub && h('small', {}, sub)), ...side);
  const act = async (b, tool, args, then) => { b.disabled = true; const r = await api.run(tool, args); b.disabled = false; out.replaceChildren(h('p', {}, r.say)); if (r.ok) await then(r); };
  const task = (i) => line(h('span', { class: i.late ? 'late' : null }, i.title), [i.late ? 'Late' : '', i.when, i.next, i.room, i.scope !== 'real' && i.scope].filter(Boolean).join(' · '),
    i.kind === 'task' ? h('button', { 'aria-label': `Done: ${i.title}`, onclick: (e) => act(e.target, 'task_done', { task: i.id }, draw) }, 'Done') : h('a', { class: 'go', href: i.open, 'aria-label': `Open: ${i.title}` }, 'Open'));
  const project = (id) => async (e) => act(e.target, 'project_ready', { project: id }, (r) => out.replaceChildren(h('section', {}, h('h2', {}, r.project.title), h('p', {}, r.say),
    list(r.tasks, task, 'No open tasks.'), r.decisions.length > 0 && h('div', {}, h('h2', {}, 'Decided'), list(r.decisions, (d) => line(d.title, d.why))), r.files.length > 0 && h('div', {}, h('h2', {}, 'Newest files'), list(r.files, (f) => line(f.title, f.when))),
    h('div', { class: 'row' }, (r.project.links || []).map((l) => h('a', { class: 'go', href: l.url }, l.name)), r.project.folder && h('small', {}, `Folder: ${r.project.folder}`)))));
  const search = async (e) => { e.preventDefault(); const q = e.target.elements.q.value.trim(); if (q) await act(e.target.querySelector('button'), 'find_all', { q }, (r) => out.replaceChildren(h('p', {}, r.say), list(r.items, (i) => line(h('a', { href: i.open }, i.title), [i.kind, i.client, i.source, i.date].filter(Boolean).join(' · ')), ''))); };
  const tidy = (e) => act(e.target, 'week_tidy', {}, (r) => out.replaceChildren(h('h2', {}, 'This week'), h('p', {}, r.say), list(r.items, (i) => line(`${i.title} (${i.count})`, `${i.items.join(', ')}. ${i.fix}`), '')));
  async function draw() {
    const s = await sync(api).catch((e) => ({ ok: false, say: `The Planner's list could not be read (${e.message}).` })), r = await api.run('today', {});
    if (!r.ok) return main.replaceChildren(h('p', {}, r.say));
    main.replaceChildren(h('section', {}, h('h2', {}, 'Today'), h('p', {}, r.say), !s.ok && h('p', {}, s.say), list(r.items, task, 'Nothing is due today.'), r.later.length > 0 && h('details', {}, h('summary', {}, `Later (${r.later.length})`), list(r.later, task, ''))),
      h('div', { class: 'two' }, h('section', {}, h('h2', {}, 'On the calendar'), list(r.events, task, 'No meetings today.')), h('section', {}, h('h2', {}, 'Trading'), list(r.trading, (t) => line(t.title, { old: 'Old news', look: 'Needs a look' }[t.state]), 'No word from the trading files.')),
        h('section', {}, h('h2', {}, 'Projects'), list(r.projects, (p) => line(p.title, p.next ? `Next: ${p.next}` : 'No next step yet', h('button', { 'aria-label': `Get me ready for ${p.title}`, onclick: project(p.id) }, 'Get ready')), 'No projects yet. Say "new project" and its name.'))));
  }
  root.append(h('form', { role: 'search', onsubmit: search }, h('input', { name: 'q', type: 'search', 'aria-label': 'Search everything', placeholder: 'Find a person, project, task or page' }), h('button', {}, 'Search'), h('button', { type: 'button', onclick: tidy }, 'Weekly tidy-up')), out, main);
  main.append(h('p', {}, 'One moment.')); return draw();
}
