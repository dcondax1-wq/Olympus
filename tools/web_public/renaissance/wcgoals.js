/* THE PLANNER: Goals (#goals; reference 05, wc-depts 2026-12-14, restyled night 12-17). Tabs: Overview · Projects · Goals · Roadmap · Archive.
 * Overview leads with ONE main item (his pick, kept in 'ren.planner.exec'; else the active project with the nearest deadline, else the nearest
 * goal): its why, progress, milestones x / y, timeline and days left; then Milestones, Next Actions, Deadlines, Roadmap / Dependencies (its
 * milestones in date order, each depending on the one before) and Weekly Alignment (today's focus, blockers, review date).
 * Built only on his own goal tree (vision -> day) and projects in plangoal.js / plancore.js: same data, nothing invented, nothing lost. */
import * as C from './plancore.js?v=7';
import * as W from './wccore.js?v=2';
import { A, h, now, sheet, closeSheet, closeAll, commit, snap, toast, quickAdd, openTask, toggleDone, field, slot } from './planui.js?v=9';
import { openGoal, openProject, gctx, renderGoals as goalTree, renderProjects as projectList } from './plangoal.js?v=9';
import { wico, head, panel, check, wbar, chip, meta, wbtn, empty, tabs, page, exec, execCommit, go, TAP } from './wctasks.js?v=7';

const LV = (id) => (C.LEVELS.find((l) => l[0] === id) || [, ''])[1];
const TABS = [['overview', 'Overview'], ['projects', 'Projects'], ['goals', 'Goals'], ['roadmap', 'Roadmap'], ['archive', 'Archive']];
let moreOpen = false, tab = 'overview';

/* ------------------------------------------------------------------ the item behind the overview (a goal or a project), in one shape */
function linkedTasks(kind, item) {
  if (kind === 'project') return A.tasks.filter((t) => t.project === item.id);
  const ps = new Set(A.st.projects.filter((p) => p.goal === item.id).map((p) => p.id));
  return A.tasks.filter((t) => t.goal === item.id || (t.project && ps.has(t.project)));
}
function view(kind, item, today) {
  const tasks = linkedTasks(kind, item);
  let pct, why, label, review = '', goal = null;
  if (kind === 'project') {
    pct = C.projectStats(item, A.tasks, A.st.focus, today).pct;
    goal = item.goal ? A.st.goals.find((g) => g.id === item.goal) : null;
    why = goal && goal.why ? goal.why : String(item.notes || '').split('\n')[0];
    label = 'Project'; review = goal ? goal.review : '';
  } else {
    pct = C.goalProgress(item, gctx()).pct; why = item.why; label = `${LV(item.level)} goal`; review = item.review; goal = item;
  }
  return { kind, item, tasks, pct, why: C.clip(why, 160), label, review, goal, open: () => (kind === 'project' ? openProject(item.id) : openGoal(item.id)) };
}

/* ------------------------------------------------------------------ small sheets */
function addMilestone(v) {
  sheet('New milestone', (b) => {
    const t = h('input', { type: 'text', maxlength: '120', placeholder: 'e.g. Client review & feedback', 'aria-label': 'Milestone', style: 'font-size:17px' });
    const d = h('input', { type: 'date', 'aria-label': 'Milestone date' });
    b.append(field('Milestone', t), field('Date', d), h('p', { class: 'hint', text: `For ${v.kind === 'project' ? 'the project' : 'the goal'} "${v.item.name || v.item.title}". Milestones in date order make the roadmap: each one depends on the one before.` }));
    b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Add milestone', () => {
      const x = C.clip(t.value, 120); if (!x) { t.focus(); toast('Name the milestone'); return; }
      if (v.item.milestones.length >= (v.kind === 'project' ? 80 : 30)) { toast('That is the most milestones one item can hold'); return; }
      v.item.milestones.push({ id: 'm' + Date.now().toString(36), text: x, due: C.validDay(d.value) ? d.value : '', done: false });
      closeSheet(); commit('Milestone added');
    })));
    setTimeout(() => t.focus(), 60);
  });
}
function addAction(v) {
  sheet('New next action', (b) => {
    b.appendChild(quickAdd({ status: '', project: v.kind === 'project' ? v.item.id : '', goal: v.kind === 'goal' ? v.item.id : '', id: 'wdQaAct', placeholder: 'e.g. prep UAT environment tue', onadd: () => closeAll() }));
    b.appendChild(h('p', { class: 'hint', text: 'Type a day to give it a due date ("fri", "jan 28"). It joins your task list, linked to this item.' }));
    setTimeout(() => { const i = document.getElementById('wdQaAct'); if (i) i.focus(); }, 60);
  });
}
function pickMain() {
  sheet('Main goal', (b) => {
    const E = exec(), cur = W.pickMain(A.st, E);
    const P = A.st.projects.filter((p) => p.status === 'active'), G = A.st.goals.filter((g) => !g.archived && !g.done);
    if (!P.length && !G.length) { b.appendChild(empty('target', 'No goals or projects yet', ['New goal', () => { closeAll(); openGoal(null, { level: 'quarter' }); }])); return; }
    b.appendChild(h('p', { class: 'hint', text: 'The overview leads with this one. Without a pick it shows the active project with the nearest deadline.' }));
    const row = (kind, x, name, sub) => h('li', { class: 'wc-row' }, check(cur && cur.item.id === x.id, 'Make main: ' + name, () => { E.main = { kind, id: x.id }; closeAll(); execCommit('Main goal set'); }),
      h('div', { class: 'main' }, h('span', { class: 't', text: name }), meta(sub)));
    if (P.length) b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Projects' }), h('ul', { class: 'wc-list' }, P.map((p) => row('project', p, p.name, p.deadline ? 'due ' + W.wmd(p.deadline) : 'no deadline')))));
    if (G.length) b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Goals' }), h('ul', { class: 'wc-list' }, G.map((g) => row('goal', g, g.title, LV(g.level) + (g.deadline ? ' · by ' + W.wmd(g.deadline) : ''))))));
    if (E.main) b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Pick automatically', () => { E.main = null; closeAll(); execCommit('Main goal: automatic'); }, 'soft')));
  });
}
function newMenu(v) {
  sheet('New', (b) => {
    const it = (icon, title, sub, fn) => h('button', { type: 'button', onclick: () => { closeAll(); fn(); } }, wico(icon), h('span', {}, h('b', { text: title }), h('small', { text: sub })));
    b.appendChild(h('div', { class: 'wc-qc' },
      it('target', 'Goal', 'Vision, annual, quarterly … daily', () => openGoal(null, { level: A.st.goals.some((g) => g.level === 'vision') ? 'quarter' : 'vision' })),
      it('folder', 'Project', 'An outcome with steps', () => openProject(null)),
      v ? it('flag', 'Milestone', 'On the main goal', () => addMilestone(v)) : null,
      v ? it('clip', 'Next action', 'A task for the main goal', () => addAction(v)) : null));
  });
}
function setReview(v) {
  const g = v.goal; if (!g) return;
  sheet('Review date', (b) => {
    const d = h('input', { type: 'date', value: g.review, 'aria-label': 'Review date' });
    b.append(field('Review this goal on', d), h('div', { class: 'row' },
      wbtn('In 7 days', () => { g.review = C.addDays(now().day, 7); closeSheet(); commit('Review in 7 days'); }, 'soft'),
      wbtn('Save', () => { g.review = C.validDay(d.value) ? d.value : ''; closeSheet(); commit('Review date saved'); })));
  });
}

/* ------------------------------------------------------------------ Overview */
/** 'Mar 10' within about ten months of today, else 'Mar 10, 2028' (narrow columns at 390 px) */
const near = (d, today) => (C.validDay(d) && Math.abs(C.daysBetween(today, d)) <= 300 ? W.md(d) : W.md(d, today));
/** the timeline: 'Jan 20 – Mar 31, 2025' (the start's year only when it is neither this year nor the end's) */
function span(a, b, today) {
  if (!C.validDay(a) || !C.validDay(b)) return W.range(a, b);
  const y = (d) => d.slice(0, 4);
  return `${W.md(a)}${y(a) !== y(b) && y(a) !== y(today) ? ', ' + y(a) : ''} – ${W.md(b)}, ${y(b)}`;
}
function mainCard(v, today) {
  const it = v.item, ms = it.milestones, md = ms.filter((m) => m.done).length, dl = it.deadline, n = dl ? C.daysBetween(today, dl) : null;
  const stat = (icon, b, s, cls) => h('div', { class: 'wd-stat' + (cls ? ' ' + cls : '') }, wico(icon), h('span', {}, h('b', { text: b }), h('small', { text: s })));
  return h('section', { class: 'wc-panel wd-main', 'aria-label': 'Main goal' },
    h('div', { class: 'wd-mtop' }, wico('target', 'xl'),
      h('div', { class: 'wd-mtx' },
        h('div', { class: 'wd-eyerow' }, h('span', { class: 'wd-eye', text: v.kind === 'project' ? 'Main project' : 'Main goal' }),
          h('button', { type: 'button', class: 'wd-kind', onclick: v.open, 'aria-label': 'Open ' + (it.name || it.title) }, h('span', {}, wico(v.kind === 'project' ? 'folder' : 'target', 'sm'), v.label))),
        h('h3', { text: it.name || it.title }), v.why ? h('p', { text: v.why }) : null)),
    h('div', { class: 'wc-prog' }, h('span', { text: 'Progress' }), h('b', { text: v.pct == null ? '—' : v.pct + '%' })),
    wbar(v.pct || 0, 'Progress of ' + (it.name || it.title)),
    v.pct == null ? meta('No measure yet: add milestones or next actions.', 'wd-pm') : null,
    h('div', { class: 'wd-stats' },
      stat('clip', `${md} / ${ms.length}`, 'Milestones'),
      stat('cal', span(it.created, dl, today) || 'Not set', 'Timeline'),
      n == null ? stat('flag', 'No deadline', 'Set one to count down') : stat('flag', n >= 0 ? `${n} day${n === 1 ? '' : 's'} left` : `${-n} day${n === -1 ? '' : 's'} late`, 'To deadline', n < 0 ? 'late' : '')),
    h('div', { class: 'wd-mfoot' }, wbtn('Open', v.open, 'ghost sm'), wbtn('Change main', pickMain, 'ghost sm')));
}
function milestonesPanel(v, today) {
  const ms = v.item.milestones.slice().map((m, i) => ({ m, i })).sort((a, b) => (a.m.due || '9999').localeCompare(b.m.due || '9999') || a.i - b.i).map((x) => x.m);
  const done = ms.filter((m) => m.done).length;
  const p = panel({ title: 'Milestones', icon: 'layers', note: ms.length ? `${done} of ${ms.length}` : '', more: v.open, moreLabel: 'Open ' + (v.item.name || v.item.title) });
  if (!ms.length) return h('button', { type: 'button', class: 'wc-panel wd-one', onclick: () => addMilestone(v) }, wico('layers'), h('span', { text: 'No milestones yet' }), h('b', {}, wico('plus'), 'Add milestone'));
  p.appendChild(h('ol', { class: 'wd-ms' }, ms.map((m) => h('li', { class: m.done ? 'done' : '' },
    h('button', { type: 'button', class: 'wd-dot', style: TAP, role: 'checkbox', 'aria-checked': String(m.done), 'aria-label': (m.done ? 'Not done: ' : 'Done: ') + m.text, onclick: () => { m.done = !m.done; commit(m.done ? 'Milestone done' : 'Milestone reopened'); } }, h('i', {}, wico('check'))),
    h('div', { class: 'wd-mst' }, h('span', { class: 't', text: m.text }), m.due ? meta(W.md(m.due, today), m.due < today && !m.done ? 'late' : '') : null)))));
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addMilestone(v) }, wico('plus'), 'Add milestone'));
  return p;
}
function actionsPanel(v, today) {
  const open = v.tasks.filter((t) => !t.done).sort((a, b) => C.score(b, today) - C.score(a, today) || C.sortTasks(a, b));
  const doneRecent = v.tasks.filter((t) => t.done && t.doneAt && Date.now() - t.doneAt < 3 * 864e5).sort((a, b) => b.doneAt - a.doneAt);
  const shown = [...doneRecent.slice(0, 1), ...open].slice(0, 3);
  const p = panel({ title: 'Next Actions', icon: 'clip', cls: 'wd-actp', note: open.length ? `${open.length} open` : '', moreLabel: 'All tasks of ' + (v.item.name || v.item.title), more: v.open });
  if (!shown.length) {
    const g = v.kind === 'goal' ? v.item : v.goal;
    if (g && g.next) {
      p.appendChild(h('ul', { class: 'wc-list' }, h('li', { class: 'wc-row' }, h('div', { class: 'main' }, h('span', { class: 't', text: g.next }), meta('Written on the goal, not a task yet')))));
      p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => { const T = now(); A.tasks.push(C.makeTask({ text: g.next, goal: g.id, project: v.kind === 'project' ? v.item.id : '', status: 'today', dept: g.dept }, T.ms)); commit('Added to Today'); } }, wico('plus'), 'Make it a task for today'));
      return p;
    }
    p.appendChild(empty(null, 'No next action yet.', ['Add next action', () => addAction(v)])); return p;
  }
  p.appendChild(h('ul', { class: 'wc-list' }, shown.map((t) => h('li', { class: 'wc-row wd-act' + (t.done ? ' done' : ''), 'data-id': t.id },
    check(t.done, (t.done ? 'Mark not done: ' : 'Done: ') + t.text, () => toggleDone(t.id)),
    h('button', { type: 'button', class: 'main', onclick: () => openTask(t.id) }, h('span', { class: 't', text: t.text }),
      t.due ? meta('Due: ' + W.wmd(t.due) + (C.isOverdue(t, today) ? ' · overdue' : ''), C.isOverdue(t, today) ? 'late' : '') : meta(t.status === 'waiting' ? 'Waiting' + (t.waitFor ? ' on ' + t.waitFor : '') : 'No due date'))))));
  p.appendChild(h('button', { type: 'button', class: 'wc-more', onclick: () => addAction(v) }, wico('plus'), 'Add next action'));
  return p;
}
function deadlinesPanel(v, today) {
  const D = W.deadlines(v.item, v.tasks, today, 4);
  const p = panel({ title: 'Deadlines', icon: 'cal', moreLabel: 'The roadmap', more: () => { tab = 'roadmap'; A.render(); } });
  if (!D.length) { p.appendChild(empty(null, 'No dates yet.', ['Add milestone', () => addMilestone(v)], 'Give the milestones or the item itself a date and the next ones line up here.')); return p; }
  p.appendChild(h('ul', { class: 'wc-list wd-dl' }, D.map((d) => h('li', { class: 'wc-row' + (d.late ? ' late' : '') }, h('i', { class: 'wd-bl', 'aria-hidden': 'true' }),
    h('span', { class: 'main' }, h('span', { class: 't', text: d.text })), h('span', { class: 'r' + (d.late ? ' late' : ''), text: near(d.due, today) })))));
  return p;
}
function roadmapPanel(v, today) {
  const R = W.roadmap(v.item.milestones, v.item.created);
  const p = panel({ title: 'Roadmap', sub: '/ Dependencies', icon: 'nodes', cls: 'wd-roadp', moreLabel: 'The whole roadmap', more: () => { tab = 'roadmap'; A.render(); } });
  if (!R.length) { p.appendChild(empty(null, 'No steps yet.', ['Add milestone', () => addMilestone(v)], 'Milestones in date order become numbered steps here, each one depending on the step before.')); return p; }
  p.appendChild(h('ol', { class: 'wd-road' }, R.map((s) => h('li', { class: 'st-' + s.state },
    h('span', { class: 'wc-num' + (s.done ? ' on' : ''), text: String(s.n) }),
    h('div', { class: 'wd-rt' }, h('span', { class: 't' }, h('b', { text: s.text }), s.dep ? h('em', { text: ` (depends on ${s.dep})` }) : null),
      meta(s.from && s.to ? `${near(s.from, today)} – ${near(s.to, today)}` : s.to ? 'by ' + near(s.to, today) : 'no date', 'tnum')),
    h('span', { class: 'wd-rs st-' + s.state, role: 'img', 'aria-label': s.done ? 'done' : s.state === 'now' ? 'in progress' : 'waiting on the step before' }, wico(s.done ? 'check' : 'refresh'))))));
  return p;
}
function alignPanel(v, today) {
  const tp = C.top3(A.tasks, today), open = v.tasks.filter((t) => !t.done);
  const focus = C.dayFocusOf(A.st, today) || (tp.pinned[0] && tp.pinned[0].text) || (open.sort((a, b) => C.score(b, today) - C.score(a, today))[0] || {}).text || '';
  const byId = C.byIdMap(A.tasks), blk = [];
  for (const t of open) { if (t.status === 'waiting') blk.push('Waiting' + (t.waitFor ? ' on ' + t.waitFor : '') + ': ' + t.text); else { const b = C.blockers(t, byId); if (b.length) blk.push(`${t.text} waits on ${b[0].text}`); } }
  if (v.kind === 'project') for (const r of v.item.risks.filter((x) => !x.closed && x.level === 'high')) blk.push('Risk: ' + r.text);
  const nextSun = C.addDays(today, (7 - C.dow(today)) % 7);
  const sec = (icon, title, body, act) => h('div', { class: 'wd-al' }, h('div', { class: 'wd-alh' }, wico(icon), h('b', { text: title }), act || null), body);
  const line = (text, muted) => h('p', { class: 'wd-alt' + (muted ? ' m' : ''), text });
  return panel({ title: 'Weekly Alignment', icon: 'target' },
    sec('cross', "Today's Focus", focus ? line(focus) : line('Not set yet: pick one on Today', true), focus ? null : wbtn('Open Today', () => go('daily'), 'ghost sm')),
    sec('warn', 'Blockers', blk.length ? h('div', {}, blk.slice(0, 3).map((x) => line(x))) : line('Nothing blocked', true)),
    sec('cal', 'Review Date', v.goal
      ? h('button', { type: 'button', class: 'wd-alt wd-altb' + (v.review ? '' : ' m'), onclick: () => setReview(v), 'aria-label': (v.review ? 'Change the review date: ' : 'Set a review date') + (v.review ? W.wmd(v.review) : '') },
        v.review ? W.wmd(v.review) + ', ' + v.review.slice(0, 4) + (v.review < today ? ' · due' : '') : 'Set a date', wico('pen', 'sm'))
      : line(`Weekly review: ${W.wmd(nextSun)}`, true)));
}
function overview(box, T) {
  const m = W.pickMain(A.st, exec());
  if (!m) {
    const e = empty(null, 'Set the one goal this week serves.', null,
      'A goal or a project with milestones, next actions and a deadline. The overview follows it: progress, roadmap, blockers, review date. Nothing is filled in for you.');
    e.appendChild(h('div', { class: 'wc-btns' },
      h('button', { type: 'button', class: 'wc-btn soft', onclick: () => openGoal(null, { level: A.st.goals.some((g) => g.level === 'vision') ? 'quarter' : 'vision' }) }, wico('plus'), 'New goal'),
      h('button', { type: 'button', class: 'wc-btn soft', onclick: () => openProject(null) }, wico('plus'), 'New project')));
    box.appendChild(panel({ title: 'Main goal', icon: 'target' }, e));
    return;
  }
  const v = view(m.kind, m.item, T.day);
  box.appendChild(mainCard(v, T.day));
  box.appendChild(h('div', { class: 'wc-grid2 wd-g2' }, actionsPanel(v, T.day), milestonesPanel(v, T.day)));
  /* what to do next first; the dates, the roadmap and the blockers of the same goal fold under one line */
  const D = W.deadlines(v.item, v.tasks, T.day, 4), d = h('details', { class: 'wc-fold wd-more', open: moreOpen || null },
    h('summary', {}, wico('nodes'), h('span', { class: 'ft' }, h('b', { text: 'Dates, roadmap and blockers' }), h('span', { text: D.length ? `Next: ${D[0].text}, ${near(D[0].due, T.day)}` : 'No dates yet' })), wico('chev-d', 'chev')),
    h('div', { class: 'wc-fold-b' }, deadlinesPanel(v, T.day), roadmapPanel(v, T.day), alignPanel(v, T.day)));
  d.addEventListener('toggle', () => { moreOpen = d.open; });
  box.appendChild(d);
}

/* ------------------------------------------------------------------ Roadmap: every dated step of every live goal and project, by month */
function roadmapAll(box, T) {
  const rows = [];
  for (const p of A.st.projects.filter((x) => x.status === 'active' || x.status === 'paused')) {
    for (const m of p.milestones) if (m.due) rows.push({ due: m.due, text: m.text, of: p.name, kind: 'Milestone', done: m.done, open: () => openProject(p.id) });
    if (p.deadline) rows.push({ due: p.deadline, text: p.name, of: 'Project deadline', kind: 'Project', done: false, open: () => openProject(p.id) });
  }
  for (const g of A.st.goals.filter((x) => !x.archived && !x.done)) {
    for (const m of g.milestones) if (m.due) rows.push({ due: m.due, text: m.text, of: g.title, kind: 'Milestone', done: m.done, open: () => openGoal(g.id) });
    if (g.deadline) rows.push({ due: g.deadline, text: g.title, of: `${LV(g.level)} goal deadline`, kind: 'Goal', done: false, open: () => openGoal(g.id) });
  }
  const live = rows.filter((r) => !r.done || r.due >= C.addDays(T.day, -31)).sort((a, b) => a.due.localeCompare(b.due) || a.text.localeCompare(b.text));
  if (!live.length) { box.appendChild(panel({ title: 'Roadmap', icon: 'nodes' }, empty('nodes', 'Nothing dated yet.', ['New goal', () => openGoal(null, { level: 'quarter' })], 'Deadlines and milestone dates of your goals and projects line up here, month by month.'))); return; }
  const months = new Map(); for (const r of live) { const k = r.due.slice(0, 7); if (!months.has(k)) months.set(k, []); months.get(k).push(r); }
  for (const [k, L] of months) {
    const [y, mo] = k.split('-').map(Number);
    box.appendChild(panel({ title: `${C.MONL[mo - 1]} ${y}`, icon: 'cal', note: `${L.filter((r) => r.done).length} of ${L.length} done` },
      h('ul', { class: 'wc-list' }, L.map((r) => { const late = !r.done && r.due < T.day; return h('li', { class: 'wc-row' + (r.done ? ' done' : '') },
        h('span', { class: 'wd-day' + (late ? ' late' : ''), text: W.md(r.due) }),
        h('button', { type: 'button', class: 'main', onclick: r.open }, h('span', { class: 't', text: r.text }), meta(r.of)),
        r.done ? h('span', { class: 'wd-rs st-done', role: 'img', 'aria-label': 'done' }, wico('check')) : chip(late ? 'late' : r.kind, late ? 'red' : r.kind === 'Milestone' ? 'line' : 'blue')); }))));
  }
}

/* ------------------------------------------------------------------ Archive: done and archived goals and projects, restorable */
function archive(box) {
  const G = A.st.goals.filter((g) => g.archived || g.done), P = A.st.projects.filter((p) => p.status === 'archived' || p.status === 'done');
  if (!G.length && !P.length) { box.appendChild(panel({ title: 'Archive', icon: 'archive' }, empty('archive', 'Nothing archived yet.', null, 'Finished and archived goals and projects are kept here, ready to restore.'))); return; }
  if (P.length) box.appendChild(panel({ title: 'Projects', icon: 'folder', note: String(P.length) }, h('ul', { class: 'wc-list' }, P.map((p) => h('li', { class: 'wc-row' },
    h('button', { type: 'button', class: 'main', onclick: () => openProject(p.id) }, h('span', { class: 't', text: p.name }), meta(p.status === 'done' ? 'Done' : 'Archived')),
    wbtn('Restore', () => { const u = snap(); p.status = 'active'; commit('Project restored', u); }, 'soft sm'))))));
  if (G.length) box.appendChild(panel({ title: 'Goals', icon: 'target', note: String(G.length) }, h('ul', { class: 'wc-list' }, G.map((g) => h('li', { class: 'wc-row' },
    h('button', { type: 'button', class: 'main', onclick: () => openGoal(g.id) }, h('span', { class: 't', text: g.title }), meta(`${LV(g.level)} · ${g.done ? 'Done' : 'Archived'}`)),
    wbtn('Restore', () => { const u = snap(); g.archived = false; g.done = false; commit('Goal restored', u); }, 'soft sm'))))));
}

/* ------------------------------------------------------------------ the page */
export function renderGoals(root) {
  root = page(root, 'wd-goals');
  const T = now(), m = W.pickMain(A.st, exec()), v = m ? view(m.kind, m.item, T.day) : null;
  const nG = A.st.goals.filter((g) => !g.archived && !g.done).length, nP = A.st.projects.filter((p) => p.status === 'active').length;
  const sum = nG || nP ? [nG ? `${nG} live goal${nG === 1 ? '' : 's'}` : '', nP ? `${nP} active project${nP === 1 ? '' : 's'}` : ''].filter(Boolean).join(' · ') : 'Nothing set yet';
  root.appendChild(head('', { sub: sum, action: ['New', () => newMenu(v), 'New goal, project, milestone or action'] }));   // a top-level page: no back chevron
  root.appendChild(tabs(TABS, tab, (k) => { tab = k; A.render(); window.scrollTo({ top: 0, behavior: 'instant' }); }, 'Goals views'));
  const box = root;
  if (tab === 'overview') { box.appendChild(slot('goals-top')); overview(box, T); box.appendChild(slot('goals-end')); }
  else if (tab === 'projects') projectList(box);
  else if (tab === 'goals') goalTree(box);
  else if (tab === 'roadmap') roadmapAll(box, T);
  else archive(box);
}
/** the Projects department (More > Projects): the same list, its own page */
export function renderProjects(root) {
  root = page(root, 'wd-goals');
  root.appendChild(h('div', { class: 'wd-acts end' }, wbtn('+ New project', () => openProject(null))));
  const box = root;
  projectList(box);
}
export const goalsTab = (k) => { if (TABS.some((x) => x[0] === k)) tab = k; };
