/* PROJECT MOMENTUM, restyled for WEEKLY COMMAND (wc-depts 2026-12-14; wcgoals.js is the page): goals (vision -> annual -> quarterly -> monthly -> weekly -> daily, as a tree) and projects (list, board, milestones,
 * decision log, risk register, budget entered by him, time tracked from focus sessions + actual minutes, archive). Only his own entries;
 * money progress comes from his Money entries (fincore.js) or the real payouts in money/truth.json, live account progress from the PC. */
import * as C from './plancore.js?v=7';
import { A, h, clear, now, btn, iconBtn, field, select, seg, bar, sheet, closeSheet, closeAll, repaintSheet, commit, save, snap, taskList, quickAdd, money, deptName, toast } from './planui.js?v=9';

export const gctx = () => ({ tasks: A.tasks, goals: A.st.goals, fin: A.fin, paid: A.paid, accts: { lit: A.M && A.M.lit, atlas: A.M && A.M.atlas } });
const LV = (id) => (C.LEVELS.find((l) => l[0] === id) || [, ''])[1];
const lvIdx = (id) => C.LEVELS.findIndex((l) => l[0] === id);
const mini = (items) => h('ul', { class: 'mini' }, items);

/* ------------------------------------------------------------------ goals (Weekly Command look, wc-depts 2026-12-14: rows in white panels, blue bars) */
const wsvg = (d) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '1.8');
  s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true'); s.setAttribute('class', 'wc-ico'); const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d); s.appendChild(p); return s; };
const I_TARGET = 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zM12 12.6a.6.6 0 1 0 0-1.2.6.6 0 0 0 0 1.2z', I_FOLDER = 'M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z';
const I_COIN = 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM14.8 9.3c-.5-.9-1.5-1.4-2.8-1.4-1.6 0-2.7.8-2.7 2s1 1.7 2.7 2.1 2.9.9 2.9 2.2-1.2 2.1-2.9 2.1c-1.4 0-2.5-.6-3-1.6M12 6.4v1.5M12 16.2v1.5';
const wpanel = (title, icon, side, ...kids) => h('section', { class: 'wc-panel' }, h('div', { class: 'wc-ph' }, wsvg(icon), h('h3', { 'aria-level': '2', text: title }), side ? h('span', { class: 'side', text: side }) : null), kids);
const wbar = (pct, label) => { const b = h('div', { class: 'wc-bar', role: 'progressbar', 'aria-label': label, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct || 0) }, h('i')); b.firstChild.style.width = Math.max(0, Math.min(100, pct || 0)) + '%'; return b; };
function gcard(g, T, depth) {
  const p = C.goalProgress(g, gctx()), pace = C.goalPace(g, p.pct, T.day), due = g.review && g.review <= T.day && !g.done;
  const li = h('li', { class: 'wc-row wd-grow' + (g.done ? ' done' : ''), style: `--d:${Math.min(depth || 0, 4)}` },
    h('button', { type: 'button', class: 'main', onclick: () => openGoal(g.id) },
      h('span', { class: 'wd-gl' }, h('span', { class: 'wc-chip' + (g.level === 'vision' ? ' black' : ' line'), text: LV(g.level) }), due ? h('span', { class: 'wc-chip amber', text: 'Review due' }) : null),
      h('span', { class: 't b', text: g.title }),
      g.level !== 'vision' || p.pct != null ? wbar(p.pct || 0, g.title) : null,
      h('span', { class: 'wc-meta', text: [p.pct != null ? `${p.pct}%` : '', p.text, g.deadline ? `by ${C.dayShort(g.deadline)}` : ''].filter(Boolean).join(' · ') }),
      g.next ? h('span', { class: 'wc-meta', text: 'Next: ' + g.next }) : null,
      pace ? h('span', { class: 'wc-meta' + (pace.ok ? '' : ' wd-warn'), text: pace.text }) : null));
  return li;
}
export function renderGoals(root) {
  const T = now(), goals = A.st.goals;
  const M = A.M;
  if (M && (M.lit || M.atlas)) {
    const rows = [];
    if (M.lit && M.lit.goal) rows.push([`${(window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior'} 50K: pass the eval`, Math.max(0, M.lit.profit || 0), M.lit.goal, `${money(M.lit.toGo)} to go`]);
    if (M.atlas && M.atlas.goal) rows.push(['ATLAS: first payout ($250 at $1,350)', Math.max(0, M.atlas.profit || 0), M.atlas.goal, M.atlas.toGo > 0 ? `${money(M.atlas.toGo)} to go` : 'ready to ask']);
    root.appendChild(wpanel('Live from your accounts', I_COIN, 'MFFU sim $',
      h('ul', { class: 'wc-list' }, rows.map(([t, v, g, s]) => h('li', { class: 'wc-row wd-acct' }, h('div', { class: 'main' }, h('span', { class: 'wd-ar' }, h('span', { class: 't', text: t }), h('span', { class: 'r tnum', text: s })), wbar(Math.round((v / g) * 100), t))))),
      h('p', { class: 'wc-src', text: 'From the live PC report. Simulated account profit, not cash. Link a goal to these with "Measure: Zlarior 50K / ATLAS".' })));
  }
  const tree = C.goalTree(goals.filter((g) => !g.done));
  const add = h('div', { class: 'wc-btns' }, h('button', { type: 'button', class: 'wc-btn', onclick: () => openGoal(null, { level: goals.some((g) => g.level === 'vision') ? 'year' : 'vision' }) }, '+ Goal'),
    goals.some((g) => g.level === 'vision') ? null : h('button', { type: 'button', class: 'wc-btn soft', onclick: () => openGoal(null, { level: 'vision' }) }, 'Write my vision'));
  if (!tree.length) {
    root.appendChild(wpanel('Goal tree', I_TARGET, '', h('div', { class: 'wc-empty' },
      h('p', { text: 'Write your vision in a sentence (where you want to be in 3 to 5 years), then an annual goal under it, a quarterly goal under that, and so on down to this week. Each goal gets a why, a deadline, a measure and a next action.' }),
      h('p', { text: 'Money goals can follow a savings goal you entered in Money, or your real payouts. Nothing is filled in for you.' }), add)));
  } else {
    root.appendChild(wpanel('Goal tree', I_TARGET, `${tree.length} live`, h('ul', { class: 'wc-list wd-tree', 'aria-label': 'Goal tree' }, tree.map(({ g, depth }) => gcard(g, T, depth))), add));
  }
  const done = goals.filter((g) => g.done && !g.archived);
  if (done.length) root.appendChild(h('p', { class: 'wc-src', text: `${done.length} finished goal${done.length === 1 ? '' : 's'} in Archive.` }));
}
export function openGoal(id, preset) {
  if (!id) {
    const p = preset || {};
    sheet('New goal', (b) => {
      const title = h('input', { type: 'text', maxlength: '120', placeholder: p.level === 'vision' ? 'In 3 to 5 years I…' : 'What do you want to reach?', 'aria-label': 'Goal', style: 'font-size:17px' });
      const lv = select(C.LEVELS, p.level || 'quarter'), dl = h('input', { type: 'date' });
      const par = select([['', 'None (top level)'], ...A.st.goals.filter((g) => !g.archived && !g.done).map((g) => [g.id, `${LV(g.level)}: ${g.title}`])], p.parent || '');
      const why = h('textarea', { rows: '2', maxlength: '600', placeholder: 'Why it matters to you' });
      b.append(title, h('div', { class: 'f2' }, field('Level', lv), field('Deadline', dl)), field('Under', par), field('Why', why));
      b.appendChild(h('div', { class: 'sh-foot' }, btn('Create goal', () => {
        const g = C.normGoal({ title: title.value, level: lv.value, deadline: dl.value, parent: par.value, why: why.value, created: now().day, review: C.addDays(now().day, 7) });
        if (!g) { title.focus(); toast('Write the goal first'); return; }
        A.st.goals.push(g); save(); A.render(); closeSheet(); openGoal(g.id);
      }, 'pri')));
    });
    return;
  }
  sheet('Goal', (b) => {
    const g = A.st.goals.find((x) => x.id === id); if (!g) { b.appendChild(h('p', { class: 'empty', text: 'This goal was deleted.' })); return; }
    const T = now(), set = (patch) => { Object.assign(g, patch); save(); A.render(); };
    const rp = (patch) => { set(patch); repaintSheet(); };
    b.appendChild(h('textarea', { rows: '2', maxlength: '120', 'aria-label': 'Goal', style: 'min-height:60px;font-size:17px', value: g.title, onchange: (e) => { const v = C.clip(e.target.value, 120); if (v) set({ title: v }); } }));
    const p = C.goalProgress(g, gctx()), pace = C.goalPace(g, p.pct, T.day);
    b.appendChild(h('div', { class: 'f' }, bar(p.pct || 0, 'Progress'), h('p', { class: 'hint', text: [p.pct != null ? `${p.pct}%` : '', p.text].filter(Boolean).join(' · ') }), pace ? h('p', { class: 'hint', text: pace.text }) : null));
    const higher = A.st.goals.filter((x) => x.id !== g.id && !x.archived && lvIdx(x.level) <= lvIdx(g.level) && !isUnder(x.id, g.id));
    b.appendChild(h('div', { class: 'f2' }, field('Level', select(C.LEVELS, g.level, (v) => rp({ level: v }))), field('Under', select([['', 'None (top level)'], ...higher.map((x) => [x.id, `${LV(x.level)}: ${x.title}`])], g.parent, (v) => rp({ parent: v })))));
    b.appendChild(field('Why it matters', h('textarea', { rows: '2', maxlength: '600', value: g.why, onchange: (e) => set({ why: e.target.value }) })));
    b.appendChild(field('Target: what does done look like?', h('input', { type: 'text', maxlength: '120', value: g.target, placeholder: 'e.g. $5,000 a month from the agency', onchange: (e) => set({ target: C.clip(e.target.value, 120) }) })));
    b.appendChild(h('div', { class: 'f2' }, field('Deadline', h('input', { type: 'date', value: g.deadline, onchange: (e) => rp({ deadline: C.validDay(e.target.value) ? e.target.value : '' }) })),
      field('Review on', h('input', { type: 'date', value: g.review, onchange: (e) => rp({ review: C.validDay(e.target.value) ? e.target.value : '' }) }))));
    b.appendChild(h('div', { class: 'row' }, btn('Reviewed: again in 7 days', () => rp({ review: C.addDays(T.day, 7) }), 'soft'), btn('In 30 days', () => rp({ review: C.addDays(T.day, 30) }), 'ghost')));
    /* the measure */
    const m = h('div', { class: 'form' }); m.appendChild(field('Measure progress by', select(C.METRICS, g.metric, (v) => rp({ metric: v }))));
    if (g.metric === 'number') m.appendChild(h('div', { class: 'f3' }, field('Now', h('input', { type: 'number', inputmode: 'decimal', value: g.cur == null ? '' : String(g.cur), onchange: (e) => rp({ cur: Number(e.target.value) || 0 }) })),
      field('Target', h('input', { type: 'number', inputmode: 'decimal', value: g.goal == null ? '' : String(g.goal), onchange: (e) => rp({ goal: Number(e.target.value) || null }) })), field('Unit', h('input', { type: 'text', maxlength: '16', value: g.unit, placeholder: 'clients', onchange: (e) => set({ unit: C.clip(e.target.value, 16) }) }))));
    if (g.metric === 'manual') m.appendChild(field('Percent done', h('input', { type: 'number', inputmode: 'numeric', min: '0', max: '100', value: String(g.pct), onchange: (e) => rp({ pct: Math.max(0, Math.min(100, Math.round(Number(e.target.value)) || 0)) }) })));
    if (g.metric === 'payouts') m.appendChild(field('Target in real payouts ($)', h('input', { type: 'number', inputmode: 'decimal', value: g.goal == null ? '' : String(g.goal), onchange: (e) => rp({ goal: Number(e.target.value) || null }) })));
    if (g.metric === 'money') m.appendChild(A.fin.length ? field('Savings goal (from Money)', select([['', 'Pick one'], ...A.fin.map((f) => [f.id, `${f.label} (${money(f.target)})`])], g.fin, (v) => rp({ fin: v })))
      : h('p', { class: 'hint' }, 'No savings goals entered in Money yet. ', h('a', { href: 'money.html', style: 'color:var(--accent);font-weight:600' }, 'Open Money')));
    b.appendChild(m);
    /* milestones */
    const ms = mini(g.milestones.map((x) => h('li', { class: x.done ? 'done' : '' }, h('input', { type: 'checkbox', 'aria-label': x.text, checked: x.done, style: 'width:22px;height:22px;accent-color:var(--sage)', onchange: (e) => { x.done = e.target.checked; rp({}); } }),
      h('span', {}, x.text, x.due ? h('small', { text: C.dayShort(x.due) }) : null), iconBtn('x', 'Remove ' + x.text, () => rp({ milestones: g.milestones.filter((y) => y !== x) })))));
    const mi = h('input', { type: 'text', maxlength: '120', placeholder: 'Milestone', 'aria-label': 'New milestone' }), md = h('input', { type: 'date', 'aria-label': 'Milestone date', style: 'max-width:150px' });
    b.appendChild(h('details', { class: 'sub', open: true }, h('summary', {}, 'Milestones', h('span', { class: 'n', text: `${g.milestones.filter((x) => x.done).length}/${g.milestones.length}` })), ms,
      h('div', { class: 'addrow' }, mi, md, btn('Add', () => { const v = C.clip(mi.value, 120); if (!v) return; g.milestones.push({ id: 'm' + Date.now().toString(36), text: v, due: C.validDay(md.value) ? md.value : '', done: false }); rp({}); }))));
    /* next action, obstacles */
    b.appendChild(field('Next action', h('input', { type: 'text', maxlength: '160', value: g.next, placeholder: 'The very next step', onchange: (e) => set({ next: C.clip(e.target.value, 160) }) })));
    if (g.next) b.appendChild(btn('Make the next action a task for today', () => { const t = C.makeTask({ text: g.next, goal: g.id, status: 'today', dept: g.dept }, T.ms); A.tasks.push(t); commit('Added to Today'); repaintSheet(); }, 'soft'));
    b.appendChild(field('Obstacles and how you will handle them', h('textarea', { rows: '2', maxlength: '600', value: g.obstacles, onchange: (e) => set({ obstacles: e.target.value }) })));
    b.appendChild(field('Department', select([['', 'None'], ...C.DEPTS], g.dept, (v) => set({ dept: v }))));
    /* linked work */
    const kids = A.st.goals.filter((x) => x.parent === g.id && !x.archived);
    b.appendChild(h('details', { class: 'sub', open: kids.length > 0 }, h('summary', {}, 'Sub-goals', h('span', { class: 'n', text: String(kids.length) })),
      kids.length ? h('ul', { class: 'wc-list wd-tree' }, kids.map((k) => gcard(k, T, 0))) : null,
      btn('+ Sub-goal', () => openGoal(null, { parent: g.id, level: (C.LEVELS[Math.min(C.LEVELS.length - 1, lvIdx(g.level) + 1)] || [])[0] }), 'ghost')));
    const linked = A.tasks.filter((t) => t.goal === g.id && !t.done), projs = A.st.projects.filter((x) => x.goal === g.id);
    b.appendChild(h('details', { class: 'sub', open: linked.length > 0 }, h('summary', {}, 'Tasks', h('span', { class: 'n', text: String(linked.length) })),
      taskList(linked.sort(C.sortTasks), T.day, {}, 'No open tasks linked. Add one below, or set Goal on any task.'), quickAdd({ goal: g.id, status: '', placeholder: 'Add a task for this goal' })));
    if (projs.length) b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Projects', h('span', { class: 'n', text: String(projs.length) })), projs.map((x) => btn(x.name, () => openProject(x.id), 'ghost'))));
    b.appendChild(h('div', { class: 'sh-foot' }, btn(g.done ? 'Not done yet' : 'Mark goal done', () => rp({ done: !g.done }), g.done ? '' : 'pri'),
      btn('Archive', () => { const undo = snap(); g.archived = true; closeSheet(); commit('Goal archived', undo); }),
      btn('Delete', () => { const undo = snap(); A.st.goals = A.st.goals.filter((x) => x.id !== g.id); for (const x of A.st.goals) if (x.parent === g.id) x.parent = g.parent; for (const t of A.tasks) if (t.goal === g.id) t.goal = ''; closeSheet(); commit('Goal deleted', undo); }, 'danger')));
  });
}
function isUnder(a, b) { let x = A.st.goals.find((g) => g.id === a), n = 0; while (x && x.parent && n++ < 20) { if (x.parent === b) return true; x = A.st.goals.find((g) => g.id === x.parent); } return false; }

/* ------------------------------------------------------------------ projects */
let pFilter = 'active', pMode = 'list';
function stageBtn(t) {
  if (t.done) return null;
  if (t.status === 'waiting') return btn('Resume', () => { C.setStatus(A.tasks, [t.id], '', now().ms); commit('Back to to-do'); repaintSheet(); }, 'ghost');
  if (t.stage === 'doing') return btn('Done', () => { const T = now(); C.complete(A.tasks, t.id, T.ms, T.day); commit('Done'); repaintSheet(); }, 'ghost');
  return btn('Start', () => { t.stage = 'doing'; C.hist(t, 'stage', 'doing', now().ms); commit('Moved to Doing'); repaintSheet(); }, 'ghost');
}
function board(tasks, T, showProj) {
  const out = h('div');
  for (const [k, l] of [['todo', 'To do'], ['doing', 'Doing'], ['waiting', 'Waiting'], ['done', 'Done']]) {
    const L = tasks[k].slice(0, k === 'done' ? 8 : 60);
    out.appendChild(h('section', { class: 'kcol' }, h('h3', {}, l, h('span', { text: String(tasks[k].length) })), taskList(L, T.day, { noProject: !showProj, side: null }, k === 'todo' ? 'Nothing to do here.' : 'Empty.')));
    const ul = out.lastChild.querySelector('ul'); if (ul) [...ul.children].forEach((li, i) => { const s = stageBtn(L[i]); if (s) li.appendChild(h('div', { class: 't-side' }, s)); });
  }
  return out;
}
export function renderProjects(root) {
  const T = now(), P = A.st.projects;
  if (!P.length) {
    root.appendChild(wpanel('Projects', I_FOLDER, '', h('div', { class: 'wc-empty' }, h('p', {}, 'A project is an outcome with several steps, like "Mercury: first paying client" or "Move to a new flat". Add one, then its tasks, milestones, a deadline and notes. Tasks you type with ', h('code', { text: '+name' }), ' join the project.'),
      h('button', { type: 'button', class: 'wc-btn', onclick: () => openProject(null) }, '+ Add my first project'))));
    return;
  }
  const counts = {}; for (const [s] of C.PROJECT_STATUS) counts[s] = P.filter((p) => p.status === s).length;
  const modes = [['active', `Active ${counts.active || ''}`.trim()], ['paused', `Paused ${counts.paused || ''}`.trim()], ['done', `Done ${counts.done || ''}`.trim()], ['board', 'Board']];
  const cur = pMode === 'board' ? 'board' : pFilter === 'archived' ? 'active' : pFilter;
  root.appendChild(h('div', { class: 'wc-seg-row' }, h('div', { class: 'wc-seg', role: 'group', 'aria-label': 'Projects view' }, modes.map(([k, l]) => h('button', { type: 'button', 'aria-pressed': String(cur === k), onclick: () => { if (k === 'board') pMode = 'board'; else { pMode = 'list'; pFilter = k; } A.render(); } }, l)))));
  if (pMode === 'board') {
    const ids = new Set(P.filter((p) => p.status === 'active').map((p) => p.id)), all = A.tasks.filter((t) => ids.has(t.project));
    const k = { todo: [], doing: [], waiting: [], done: [] };
    for (const p of ids) { const x = C.kanban(all, p); for (const c of Object.keys(k)) k[c].push(...x[c]); }
    k.done = k.done.filter((t) => t.doneAt && T.ms - t.doneAt < 7 * 864e5).sort((a, b) => b.doneAt - a.doneAt);
    root.appendChild(h('p', { class: 'wc-src', text: 'All active projects. Done shows the last 7 days.' }));
    root.appendChild(board(k, T, true));
    return;
  }
  const L = P.filter((p) => p.status === cur).sort((a, b) => (a.deadline || '9999').localeCompare(b.deadline || '9999') || a.name.localeCompare(b.name));
  if (!L.length) { root.appendChild(wpanel('Projects', I_FOLDER, '', h('div', { class: 'wc-empty' }, h('p', { text: `No ${cur} projects.` }), cur === 'active' ? h('button', { type: 'button', class: 'wc-btn', onclick: () => openProject(null) }, '+ New project') : null))); return; }
  root.appendChild(h('div', { class: 'wc-stack' }, L.map((p) => {
    const s = C.projectStats(p, A.tasks, A.st.focus, T.day);
    return h('button', { type: 'button', class: 'wc-panel wd-pcard', onclick: () => openProject(p.id) },
      h('span', { class: 'wd-pt' }, wsvg(I_FOLDER), h('b', { text: p.name }), p.dept ? h('span', { class: 'wc-chip line', text: deptName(p.dept) }) : null),
      h('span', { class: 'wc-prog' }, h('span', { text: `${s.done} of ${s.total} tasks${p.milestones.length ? ` · ${p.milestones.filter((m) => m.done).length} of ${p.milestones.length} milestones` : ''}` }), h('b', { text: s.pct == null ? '—' : s.pct + '%' })),
      wbar(s.pct || 0, p.name),
      h('span', { class: 'wc-meta', text: [`${s.open} open`, s.doing ? `${s.doing} doing` : '', s.overdue ? `${s.overdue} overdue` : '', p.deadline ? `${s.late ? 'was due' : 'due'} ${C.dayWord(p.deadline, T.day)}` : 'no deadline', s.mins ? `${C.fmtDur(s.mins)} tracked` : ''].filter(Boolean).join(' · ') }));
  })));
}
export function openProject(id) {
  if (!id) {
    sheet('New project', (b) => {
      const name = h('input', { type: 'text', maxlength: '80', placeholder: 'Project name', 'aria-label': 'Project name', style: 'font-size:17px' });
      const dept = select([['', 'None'], ...C.DEPTS], ''), dl = h('input', { type: 'date' });
      b.append(name, h('div', { class: 'f2' }, field('Department', dept), field('Deadline', dl)));
      b.appendChild(h('div', { class: 'sh-foot' }, btn('Create project', () => {
        const p = C.normProject({ name: name.value, dept: dept.value, deadline: dl.value, created: now().day });
        if (!p) { name.focus(); toast('Name the project'); return; }
        A.st.projects.push(p); save(); A.render(); closeSheet(); openProject(p.id);
      }, 'pri')));
    });
    return;
  }
  sheet('Project', (b) => {
    const p = A.st.projects.find((x) => x.id === id); if (!p) { b.appendChild(h('p', { class: 'empty', text: 'This project was deleted.' })); return; }
    const T = now(), set = (patch) => { Object.assign(p, patch); save(); A.render(); }, rp = (patch) => { set(patch); repaintSheet(); };
    const s = C.projectStats(p, A.tasks, A.st.focus, T.day);
    b.appendChild(h('input', { type: 'text', maxlength: '80', 'aria-label': 'Project name', style: 'font-size:17px;font-weight:600', value: p.name, onchange: (e) => { const v = C.clip(e.target.value, 80); if (v) set({ name: v }); } }));
    b.appendChild(h('div', { class: 'f' }, bar(s.pct || 0, 'Progress'), h('p', { class: 'hint', text: `${s.done} of ${s.total} tasks done${p.milestones.length ? `, ${p.milestones.filter((m) => m.done).length} of ${p.milestones.length} milestones` : ''} · time tracked ${C.fmtDur(s.mins)} (focus sessions + actual minutes)` })));
    b.appendChild(seg(C.PROJECT_STATUS, p.status, (v) => rp({ status: v }), 'Status'));
    b.appendChild(h('div', { class: 'f2' }, field('Department', select([['', 'None'], ...C.DEPTS], p.dept, (v) => set({ dept: v }))), field('Deadline', h('input', { type: 'date', value: p.deadline, onchange: (e) => rp({ deadline: C.validDay(e.target.value) ? e.target.value : '' }) }))));
    b.appendChild(field('Serves goal', select([['', 'None'], ...A.st.goals.filter((g) => !g.archived).map((g) => [g.id, g.title])], p.goal, (v) => set({ goal: v }))));
    b.appendChild(h('details', { class: 'sub', open: true }, h('summary', {}, 'Tasks', h('span', { class: 'n', text: `${s.open} open` })), board(C.kanban(A.tasks, p.id), T, false), quickAdd({ project: p.id, status: '', placeholder: 'Add a task to this project' })));
    const msl = mini(p.milestones.map((x) => h('li', { class: x.done ? 'done' : '' }, h('input', { type: 'checkbox', 'aria-label': x.text, checked: x.done, style: 'width:22px;height:22px;accent-color:var(--sage)', onchange: (e) => { x.done = e.target.checked; rp({}); } }),
      h('span', {}, x.text, x.due ? h('small', { text: C.dayShort(x.due) }) : null), iconBtn('x', 'Remove ' + x.text, () => rp({ milestones: p.milestones.filter((y) => y !== x) })))));
    const mi = h('input', { type: 'text', maxlength: '120', placeholder: 'Milestone', 'aria-label': 'New milestone' }), md = h('input', { type: 'date', 'aria-label': 'Milestone date', style: 'max-width:150px' });
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Milestones', h('span', { class: 'n', text: `${p.milestones.filter((x) => x.done).length}/${p.milestones.length}` })), msl,
      h('div', { class: 'addrow' }, mi, md, btn('Add', () => { const v = C.clip(mi.value, 120); if (!v) return; p.milestones.push({ id: 'm' + Date.now().toString(36), text: v, due: C.validDay(md.value) ? md.value : '', done: false }); rp({}); }))));
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Notes', h('span', { class: 'n', text: p.notes ? 'written' : '' })), h('textarea', { rows: '5', maxlength: '3000', 'aria-label': 'Project notes', value: p.notes, onchange: (e) => set({ notes: e.target.value }) })));
    /* decision log */
    const dt = h('input', { type: 'text', maxlength: '200', placeholder: 'What you decided', 'aria-label': 'Decision' }), dw = h('textarea', { rows: '2', maxlength: '600', placeholder: 'Why (the reason you will want to remember)', 'aria-label': 'Why' });
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Decision log', h('span', { class: 'n', text: String(p.decisions.length) })),
      mini(p.decisions.slice().reverse().map((x) => h('li', {}, h('span', {}, x.text, h('small', { text: `${x.day ? C.dayShort(x.day) + ' · ' : ''}${x.why}` })), iconBtn('x', 'Remove decision', () => rp({ decisions: p.decisions.filter((y) => y !== x) }))))),
      h('div', { class: 'form', style: 'margin-top:8px' }, dt, dw, btn('Log decision', () => { const v = C.clip(dt.value, 200); if (!v) return; p.decisions.push({ id: 'd' + Date.now().toString(36), day: T.day, text: v, why: dw.value.slice(0, 600) }); rp({}); }))));
    /* risks */
    const rt = h('input', { type: 'text', maxlength: '200', placeholder: 'What could go wrong', 'aria-label': 'Risk' }), rl = select([['low', 'Low'], ['med', 'Medium'], ['high', 'High']], 'med', null, { 'aria-label': 'Risk level' }), rpn = h('input', { type: 'text', maxlength: '400', placeholder: 'Plan if it happens', 'aria-label': 'Plan' });
    const open = p.risks.filter((r) => !r.closed);
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Risk register', h('span', { class: 'n', text: `${open.length} open` })),
      mini(p.risks.map((x) => h('li', { class: x.closed ? 'done' : '' }, h('span', {}, h('span', { class: 'chip ' + (x.level === 'high' ? 'p1' : x.level === 'med' ? 'p2' : ''), text: x.level === 'med' ? 'medium' : x.level }), ' ', x.text, x.plan ? h('small', { text: 'Plan: ' + x.plan }) : null),
        btn(x.closed ? 'Reopen' : 'Close', () => { x.closed = !x.closed; rp({}); }, 'ghost')))),
      h('div', { class: 'form', style: 'margin-top:8px' }, rt, h('div', { class: 'f2' }, rl, rpn), btn('Add risk', () => { const v = C.clip(rt.value, 200); if (!v) return; p.risks.push({ id: 'r' + Date.now().toString(36), text: v, level: rl.value, plan: rpn.value.slice(0, 400), closed: false }); rp({}); }))));
    /* budget: entered by him */
    const left = p.budget.plan != null && p.budget.spent != null ? p.budget.plan - p.budget.spent : null;
    b.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Budget', h('span', { class: 'n', text: p.budget.plan != null ? `${money(p.budget.spent || 0)} of ${money(p.budget.plan)}` : 'not set' })),
      h('div', { class: 'f2' }, field('Planned $', h('input', { type: 'number', inputmode: 'decimal', min: '0', value: p.budget.plan == null ? '' : String(p.budget.plan), onchange: (e) => rp({ budget: { ...p.budget, plan: e.target.value === '' ? null : Math.max(0, Number(e.target.value) || 0) } }) })),
        field('Spent $', h('input', { type: 'number', inputmode: 'decimal', min: '0', value: p.budget.spent == null ? '' : String(p.budget.spent), onchange: (e) => rp({ budget: { ...p.budget, spent: e.target.value === '' ? null : Math.max(0, Number(e.target.value) || 0) } }) }))),
      h('p', { class: 'hint', text: `Entered by you, kept with this project only (not in the Money totals).${left != null ? ` ${left >= 0 ? money(left) + ' left' : money(-left) + ' over'}.` : ''}` })));
    b.appendChild(h('div', { class: 'sh-foot' },
      p.status === 'archived' ? btn('Unarchive', () => rp({ status: 'active' })) : btn('Archive', () => { const undo = snap(); p.status = 'archived'; closeSheet(); commit('Project archived', undo); }),
      btn('Delete', () => { const undo = snap(); A.st.projects = A.st.projects.filter((x) => x.id !== p.id); for (const t of A.tasks) if (t.project === p.id) t.project = ''; closeSheet(); commit('Project deleted (its tasks stay)', undo); }, 'danger')));
  });
}
A.openGoal = (id) => openGoal(id);
A.openProject = (id) => openProject(id);
export { closeAll, clear };
