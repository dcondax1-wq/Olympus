/* PLANNER ADD (p-add, wave 12-26): one box for everything. Type or speak "call mom tomorrow 3pm 20 min every Friday"; what was understood stands
 * under it as chips he can tap to change before anything is saved. A pasted list, a calendar file, templates and the calendar file out live here too.
 *
 *   openAdd(api, day, opts)   the sheet the page's one Add button opens. opts: { text (prefilled, never saved by itself), full: { task, event, priority,
 *                             goal, win, waiting } (the page's own full forms, called with what was understood) }
 *   planner.html#x/add        the same as a full page; #x/add/call%20mom%20at%203 fills the box (an iPhone Shortcut or a share can open it)
 *
 * It takes no room on Today or Week (no slots). Saving goes through planui commit(): one step, one Undo. Text only (textContent), also for files. */
import { makeCore, KINDS } from './add-core.js?v=1';

const HINT = { task: 'Call mom tomorrow 3pm', event: 'Dinner with Sam Friday 7pm', priority: 'The outcome that matters most', goal: 'Send 3 proposals', win: 'Finished the first demo site', waiting: 'Logo files from the client by Friday' };
/* one example a visit: he learns what it understands without a page of help */
const TASKS = ['Call mom tomorrow 3pm', 'Gym in 20 min for 1h', 'Pay rent every month on the 1st', 'Pack: passport, charger, keys', 'Send the invoice friday 9am !1', 'Bins out every tuesday night', 'Study mon, wed and fri 6pm', 'Renew the plates by jan 15'];
const VERB = { task: 'Add task', event: 'Add event', priority: 'Add priority', goal: 'Add goal', win: 'Add win', waiting: 'Add to waiting' };
const coreOf = new WeakMap();
const parts = (p) => `${p.checklist.length} part${p.checklist.length === 1 ? '' : 's'}`;
let shown = null;   // the open sheet's own state, so a detour (a list, a file) comes back to the same sentence

function env(api) {
  const { C, ui } = api; if (!coreOf.has(C)) coreOf.set(C, makeCore(C));
  const X = coreOf.get(C), now = () => (ui.now ? ui.now() : { ms: Date.now(), ...C.nowOf(new Date()) });
  /* opened by the page's own button there is no host api: the same key, read and written the same way */
  const KEY = 'olympus.plx.add', own = { get: () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }, set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); return true; } catch (e) { return false; } } };
  const box = typeof api.store === 'function' ? api.store('add', { tpl: [], off: [] }) : own;
  return { api, C, ui, X, A: ui.A, h: ui.h, clear: ui.clear, now, box, css: loadCss() };
}
function loadCss() {
  if (document.querySelector('link[data-plx-css="add"]')) return true;
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.onload = () => dispatchEvent(new Event('plx-add-look')); l.dataset.plxCss = 'add'; l.href = new URL('./add.css?v=1', import.meta.url).href; document.head.appendChild(l); return true;
}

loadCss();   // with the file itself, so the first sheet opens dressed

/* ------------------------------------------------------------------ the box */
/** builds the add box into el. o: { day, text, full, page: true on #x/add, done() after a save, tools: the three quiet rows } */
function addBox(E, el, S, o) {
  const { C, ui, X, A, h, clear } = E, id = 'plxAddText';
  const inp = h('textarea', { id, class: 'pa-in', rows: '1', maxlength: '2000', autocomplete: 'off', autocapitalize: 'sentences', enterkeyhint: 'done', 'aria-label': 'What do you want to add?', 'aria-describedby': 'plxAddSaw' });
  const mic = micFor(E, inp), row = h('div', { class: 'pa-box' }, inp, mic);
  const saw = h('div', { class: 'pa-saw', id: 'plxAddSaw', 'aria-live': 'polite' }), kinds = h('div', { class: 'pa-kinds', role: 'group', 'aria-label': 'What it is' });
  const go = h('div', { class: 'pa-go' }), rest = h('div', { class: 'pa-rest' }), said = h('p', { class: 'pa-said', role: 'status' });
  el.append(row, said, saw, go, kinds, rest);
  inp.value = S.text || '';

  const read = () => {
    const T = E.now(), p = X.parse(S.text, T.day, T.min, { ms: T.ms, keep: S.keep, kind: S.kind, wake: A.st.prefs.wake });
    if (!p.due && S.day && S.day > T.day && (p.kind === 'task' || p.kind === 'event') && p.status !== 'someday') { p.due = S.day; p.status = ''; p.guess.due = true; }
    if (p.kind === 'event') { p.cal = X.calFor(p); if (!p.due) { p.due = T.day; p.guess.due = true; } }
    for (const k of Object.keys(S.over)) { p[k] = S.over[k]; delete p.guess[k]; }
    if ('due' in S.over) { p.status = p.due ? '' : 'inbox'; if (!p.due) { p.time = ''; p.recur = null; } }
    if (p.time && !p.due) p.due = T.day; if (p.recur && !p.due) p.due = C.firstDue(p.recur, T.day); if (p.due) p.status = '';
    return p;
  };
  const size = () => { inp.style.height = 'auto'; inp.style.height = Math.min(160, inp.scrollHeight) + 'px'; };
  const set = (f, v) => { S.over[f] = v; S.edit = ''; draw(); inp.focus({ preventScroll: true }); };

  function chipRow(p) {
    const T = E.now(), out = [], ev = p.kind === 'event', plan = ev || p.kind === 'task';
    const add = (f, text, label, tone) => out.push(h('button', { type: 'button', class: 'pa-chip' + (p.guess[f] ? ' guess' : '') + (tone ? ' ' + tone : ''), 'aria-expanded': String(S.edit === f), 'aria-label': `${label}: ${text}${p.guess[f] ? ' (a guess)' : ''}. Change`, onclick: () => { S.edit = S.edit === f ? '' : f; draw(); } }, text));
    if (plan || p.kind === 'waiting' || p.kind === 'win') if (p.due) add('due', C.dayWord(p.due, T.day), 'Day');
    if (plan) {
      if (p.time) add('time', C.fmtTime(p.time) + (ev && p.est ? ` to ${C.fmtTime(C.toHm(C.toMin(p.time) + p.est))}` : ''), 'Time');
      if (p.est && !(ev && p.time)) add('est', C.fmtDur(p.est), 'Length'); if (p.nth) out.push(h('span', { class: 'pa-chip still', text: X.nthWords(p.nth) })); else if (p.recur) add('recur', C.recurWords(p.recur), 'Repeats');
      if (ev && p.recur && p.until) add('until', 'Until ' + C.dayWord(p.until, T.day), 'Ends'); if (ev && p.remind) add('remind', (C.REMINDS.find((r) => r[0] === p.remind) || [, ''])[1], 'Reminder');
      if (ev) add('cal', (C.CALS.find((c) => c.id === p.cal) || {}).label || 'Personal', 'Calendar');
      if (!ev && p.prio) add('prio', (C.PRIOS.find((x) => x[0] === p.prio) || [])[2] + ' priority', 'Priority'); if (!ev && p.dept) add('dept', (C.DEPTS.find((d) => d[0] === p.dept) || [, ''])[1], 'Area');
      if (!ev && p.energy) add('energy', (C.ENERGY.find((x) => x[0] === p.energy) || [, ''])[1], 'Energy'); if (p.checklist.length) add('checklist', parts(p), 'Parts');
      if (!ev && p.project) { const pr = ui.projectByName ? ui.projectByName(p.project) : null; out.push(h('span', { class: 'pa-chip still', text: pr ? pr.name : '#' + p.project })); }
      if (!ev) for (const t of [...p.tags.filter((x) => x !== p.dept).map((x) => '#' + x), ...p.ctx.map((x) => '@' + x)]) out.push(h('span', { class: 'pa-chip still', text: t }));
    }
    if (p.kind === 'waiting') add('who', p.who ? 'From ' + p.who : 'From whom?', 'From');
    if (p.kind === 'win') add('win', (C.WIN_KINDS.find((k) => k[0] === (S.over.win || 'milestone')) || [, ''])[1], 'Kind');
    /* offers: things he did not say; one tap takes them */
    const of = X.offers(p, A.tasks), off = (text, f, v, label) => out.push(h('button', { type: 'button', class: 'pa-chip offer', 'aria-label': label, onclick: () => set(f, v) }, h('i', { 'aria-hidden': 'true' }, '+'), text));
    if (p.kind === 'task') {
      if (!p.due && p.status !== 'someday' && !('due' in S.over)) { off('Today', 'due', T.day, 'Do it today'); off('Tomorrow', 'due', C.addDays(T.day, 1), 'Do it tomorrow'); }
      if (of.est && !('est' in S.over)) off(`${C.fmtDur(of.est)}, as usual`, 'est', of.est, `Length ${C.fmtDur(of.est)}, from ${of.estN} earlier`);
      if (of.dept && !('dept' in S.over)) off((C.DEPTS.find((d) => d[0] === of.dept) || [, ''])[1], 'dept', of.dept, 'Area ' + of.dept);
    }
    return out;
  }
  function editor(p) {
    const T = E.now(), f = S.edit, box = h('div', { class: 'pa-edit' });
    const pick = (opts, cur, fn, label) => box.appendChild(h('div', { class: 'pa-pick', role: 'group', 'aria-label': label }, opts.map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(JSON.stringify(v) === JSON.stringify(cur)), onclick: () => fn(v) }, l))));
    const field = (type, val, label, fn, extra) => { const i = h('input', { type, value: val || '', 'aria-label': label, ...(extra || {}), onchange: (e) => fn(e.target.value) }); box.appendChild(h('label', { class: 'pa-f' }, h('span', { text: label }), i)); return i; };
    if (f === 'due') {
      const ds = p.kind === 'win' ? [0, -1, -2, -3] : [0, 1, 2, 3, 4, 5, 6];
      pick([...ds.map((k) => { const d = C.addDays(T.day, k); return [d, k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : k === -1 ? 'Yesterday' : C.WD[C.dow(d)] + ' ' + Number(d.slice(8))]; }), ...(p.kind === 'task' || p.kind === 'waiting' ? [['', 'No day']] : [])], p.due, (v) => set('due', v), 'Day');
      field('date', p.due, 'Another day', (v) => { if (C.validDay(v)) set('due', v); });
    } else if (f === 'time') { field('time', p.time, 'Starts', (v) => { if (C.hmOk(v)) set('time', v); }); if (p.kind === 'event') pick([[30, '30 min'], [60, '1 h'], [90, '1.5 h'], [120, '2 h'], [180, '3 h']], p.est || 60, (v) => set('est', v), 'Length'); pick([['', p.kind === 'event' ? 'All day' : 'No time']], null, () => set('time', ''), 'Time'); }
    else if (f === 'est') pick([[5, '5 min'], [15, '15 min'], [20, '20 min'], [30, '30 min'], [45, '45 min'], [60, '1 h'], [90, '1.5 h'], [120, '2 h'], [null, 'No length']], p.est, (v) => set('est', v), 'Length');
    else if (f === 'recur') { const d = p.due || T.day, w = C.dow(d), dom = Number(d.slice(8)); pick([[null, 'Once'], [{ f: 'day', n: 1 }, 'Every day'], [{ f: 'week', n: 1, wd: [1, 2, 3, 4, 5] }, 'Weekdays'], [{ f: 'week', n: 1, wd: [w] }, 'Every ' + C.WD[w]], [{ f: 'week', n: 2, wd: [w] }, 'Every 2 weeks'], [{ f: 'month', n: 1, dom }, 'Every month'], [{ f: 'year', n: 1, dom }, 'Every year']], p.recur, (v) => set('recur', v), 'Repeats'); if (p.kind === 'event' && p.recur) field('date', p.until, 'Ends (optional)', (v) => set('until', C.validDay(v) ? v : '')); }
    else if (f === 'until') { field('date', p.until, 'Last day', (v) => { if (C.validDay(v)) set('until', v); }); pick([['', 'No end']], null, () => set('until', ''), 'Ends'); }
    else if (f === 'remind') pick(C.REMINDS, p.remind, (v) => set('remind', v), 'Reminder');
    else if (f === 'cal') pick(C.CALS.filter((c) => c.own).map((c) => [c.id, c.label]), p.cal, (v) => set('cal', v), 'Calendar');
    else if (f === 'prio') pick(C.PRIOS.map((x) => [x[0], x[2]]), p.prio, (v) => set('prio', v), 'Priority');
    else if (f === 'dept') pick([...C.DEPTS, ['', 'No area']], p.dept, (v) => set('dept', v), 'Area');
    else if (f === 'energy') pick(C.ENERGY, p.energy, (v) => set('energy', v), 'Energy');
    else if (f === 'win') pick(C.WIN_KINDS, S.over.win || 'milestone', (v) => set('win', v), 'Kind of win');
    else if (f === 'who') field('text', p.who, 'From whom', (v) => set('who', C.clip(v, 60)), { maxlength: '60' });
    else if (f === 'checklist') { const ta = h('textarea', { rows: String(Math.min(8, p.checklist.length + 1)), 'aria-label': 'Parts, one a line' }); ta.value = p.checklist.map((t) => t.text || t).join('\n'); ta.addEventListener('change', () => set('checklist', ta.value.split('\n').map((t) => C.clip(t, 120)).filter(Boolean).slice(0, 40))); box.appendChild(ta); }
    const T0 = E.now(), src = ['due', 'time', 'est', 'recur', 'prio', 'checklist', 'energy', 'remind', 'dept'].includes(f) && !(f in S.over) ? X.phraseOf(S.text, f, T0.day, T0.min, { ms: T0.ms, keep: S.keep, kind: S.kind }) : '';
    if (src) box.appendChild(h('button', { type: 'button', class: 'pa-back', onclick: () => { S.keep.push(src); S.edit = ''; draw(); } }, f === 'checklist' ? 'Keep it all in the title' : `Keep “${src}” in the title`));
    return box;
  }
  /** where it goes, only when the chips do not already say it */
  function where(p) {
    const T = E.now(), ws = C.weekStart(S.day || T.day), wk = ws === C.weekStart(T.day) ? 'this week' : `the week of ${C.weekLabel(ws)}`;
    if (p.kind === 'task' && !p.due) return h('p', { class: 'pa-where', text: p.status === 'someday' ? 'Goes to Someday, under Later.' : 'No day yet, so it waits in your Inbox, under Later.' });
    if (p.kind === 'goal') return h('p', { class: 'pa-where', text: `A goal for ${wk}.` });
    if (p.kind === 'priority') {
      const P = C.weekPlan(A.st, ws).priorities, free = P.findIndex((x) => !x.text); if (free >= 0) { S.slot = free; return h('p', { class: 'pa-where', text: `Number ${free + 1} of 3 for ${wk}.` }); }
      if (S.slot == null || !(S.slot >= 0)) S.slot = -1;
      return h('div', { class: 'pa-edit' }, h('p', { class: 'pa-where', text: `There are three for ${wk} already. Which one does it replace?` }), h('div', { class: 'pa-pick col', role: 'group', 'aria-label': 'Replace' }, P.map((x, i) => h('button', { type: 'button', 'aria-pressed': String(S.slot === i), onclick: () => { S.slot = i; draw(); } }, x.text))));
    }
    return null;
  }
  function warn(p) {
    const T = E.now();
    if (p.early && !('time' in S.over) && (p.kind === 'task' || p.kind === 'event')) { const pm = C.toHm(C.toMin(p.time) + 720); return h('div', { class: 'pa-warn' }, h('span', { text: `${C.fmtTime(p.time)}, before dawn?` }), h('button', { type: 'button', onclick: () => set('time', pm) }, `Make it ${C.fmtTime(pm)}`)); }
    if ((p.kind === 'task' || p.kind === 'event') && p.due === T.day && p.time && C.toMin(p.time) < T.min) { const next = p.recur ? C.nextDue(p.recur, T.day) : C.addDays(T.day, 1); return h('div', { class: 'pa-warn' }, h('span', { text: `${C.fmtTime(p.time)} has passed.` }), h('button', { type: 'button', onclick: () => set('due', next) }, C.dayWord(next, T.day) + ' instead')); }
    const c = X.clash(p, A.st, A.tasks, T.day, T.min); if (!c) return null;
    return h('div', { class: 'pa-warn' }, h('span', { text: `Same time as ${c.with}.` }), c.free && c.free !== p.time ? h('button', { type: 'button', onclick: () => set('time', c.free) }, `Free at ${C.fmtTime(c.free)}`) : null);
  }
  function draw() {
    const has = !!S.text.trim(), p = has ? read() : null, kind = p ? p.kind : S.kind || 'task'; size();
    inp.placeholder = kind === 'task' ? TASKS[(S.hint || 0) % TASKS.length] : HINT[kind]; clear(saw); clear(go); clear(rest); clear(kinds);
    const many = p && !S.one ? X.splitSaid(S.text) : []; S.many = many;
    if (p) {
      saw.appendChild(many.length ? h('ol', { class: 'pa-many' }, many.map((t) => h('li', { text: t }))) : h('p', { class: 'pa-title', text: p.text })); const ch = many.length ? [] : chipRow(p); if (ch.length) saw.appendChild(h('div', { class: 'pa-chips' }, ch));
      if (S.edit) saw.appendChild(editor(p));
      if (!many.length) for (const n of [warn(p), where(p)]) if (n) saw.appendChild(n);
    }
    for (const [k, l] of KINDS) kinds.appendChild(h('button', { type: 'button', 'aria-pressed': String(k === kind), onclick: () => { S.kind = k; S.edit = ''; draw(); inp.focus({ preventScroll: true }); } }, ui.ico({ task: 'checkbox', event: 'calendar', priority: 'bolt', goal: 'target', win: 'trophy', waiting: 'hourglass' }[k]), h('span', { text: l })));
    if (many.length) go.append(h('button', { type: 'button', class: 'wc-btn', onclick: split }, `Make it ${many.length} entries`), h('button', { type: 'button', class: 'wc-btn soft', onclick: () => { S.one = true; draw(); } }, 'Keep it as one'));
    else if (p) {
      go.append(h('button', { type: 'button', class: 'wc-btn', disabled: kind === 'priority' && !(S.slot >= 0), onclick: () => save(false) }, VERB[kind]), h('button', { type: 'button', class: 'wc-btn soft', disabled: kind === 'priority' && !(S.slot >= 0), onclick: () => save(true) }, 'Add, then another'));
      if (o.full && o.full[kind]) rest.appendChild(h('button', { type: 'button', class: 'pa-link', onclick: () => { ui.closeAll && ui.closeAll(); o.full[kind](p); } }, 'Open the full form'));
    } else if (o.tools !== false) tools(E, rest, S, o);
  }
  const split = () => listSheet(E, { text: S.many.join('\n'), day: S.day });
  function save(more) {
    const T = E.now(), p = read(), n = store(E, p, S, T); if (!n) { ui.toast('Write a few words first'); return; }
    S.text = ''; S.one = false; S.keep = []; S.over = {}; S.edit = ''; S.slot = null; if (!more) S.kind = ''; inp.value = '';
    const lab = `${VERB[p.kind].replace('Add', 'Added')}${p.due && (p.kind === 'task' || p.kind === 'event') ? ' · ' + C.dayWord(p.due, T.day) + (p.time ? ' ' + C.fmtTime(p.time) : '') : ''}`;
    const undoAt = ui.undoTop ? ui.undoTop() : null; ui.commit(lab); const step = ui.undoTop ? ui.undoTop() : null;
    if (!more && !o.page) { shown = null; ui.closeAll(); return; }
    /* a dialog covers the page's own note, so the box says it too, with its Undo */
    clear(said); said.append(lab, ' ', step && step !== undoAt ? h('button', { type: 'button', class: 'pa-link', onclick: () => { if (ui.undoTop() === step) ui.undoLast(); clear(said); } }, 'Undo') : ''); draw(); inp.focus({ preventScroll: true });
  }
  inp.addEventListener('input', () => { if (/\n/.test(inp.value)) inp.value = inp.value.replace(/\n+/g, ' '); S.text = inp.value; if (!S.text.trim()) { S.keep = []; S.over = {}; S.one = false; } S.edit = ''; clear(said); draw(); });
  inp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); if (S.many && S.many.length) split(); else if (S.text.trim()) save(!!o.page || e.shiftKey); } });
  /* a whole list or a calendar file dropped into the box opens as a list to look at, never as one long task */
  inp.addEventListener('paste', (e) => { const t = e.clipboardData ? e.clipboardData.getData('text/plain') : ''; if (/BEGIN:VCALENDAR/i.test(t)) { e.preventDefault(); icsSheet(E, t); } else if (t.trim().split(/\n/).filter((l) => l.trim()).length > 1) { e.preventDefault(); listSheet(E, { text: t, day: S.day }); } });
  draw(); requestAnimationFrame(size); addEventListener('plx-add-look', size, { once: true }); return { focus: () => inp.focus({ preventScroll: true }), draw };
}
/** puts one understood entry into the plan (no commit) */
function store(E, p, S, T) {
  const { C, A, X, ui } = E, ws = C.weekStart((S && S.day) || T.day); if (!C.clip(p.text, 200)) return 0;
  if (p.kind === 'event') { const ev = X.eventsOf(p, T.day); if (!ev.length || A.st.events.length + ev.length > C.MAX.events) return 0; A.st.events.push(...ev); return ev.length; }
  if (p.kind === 'goal') { const g = C.normGoal({ title: p.text, level: 'week', deadline: C.addDays(ws, 6), created: T.day, metric: 'auto' }); if (!g) return 0; A.st.goals.push(g); return 1; }
  if (p.kind === 'win') { const w = C.normWin({ text: p.text, kind: (S && S.over.win) || 'milestone', day: p.due && p.due <= T.day ? p.due : T.day, source: 'manual' }); if (!w) return 0; A.st.wins.push(w); return 1; }
  if (p.kind === 'waiting') { const w = C.normWaiting({ text: p.text, who: p.who, due: p.due, since: T.day }); if (!w) return 0; A.st.waiting.push(w); return 1; }
  if (p.kind === 'priority') { const W = C.weekRef(A.st, ws), i = S && S.slot >= 0 ? S.slot : W.priorities.findIndex((x) => !x.text); if (i < 0) return 0; W.priorities[i] = { text: C.clip(p.text, 140), done: false }; W.at = T.ms; return 1; }
  const q = { ...p, tags: [...p.tags] }, pr = p.project && ui.projectByName ? ui.projectByName(p.project) : null; if (p.project && !pr) q.tags.push(p.project.slice(0, 24)); q.project = pr ? pr.id : '';
  const t = X.taskOf(q, T.ms); if (!t || A.tasks.length >= C.MAX.tasks) return 0; A.tasks.push(t); return 1;
}
function micFor(E, inp) {
  const { h, ui } = E, SR = window.SpeechRecognition || window.webkitSpeechRecognition; if (!SR) return null; let rec = null;
  const b = h('button', { type: 'button', class: 'pa-mic', 'aria-label': 'Speak it', title: 'Speak it' }, ui.icon('mic'));
  const end = () => { rec = null; b.classList.remove('on'); b.setAttribute('aria-label', 'Speak it'); };
  b.addEventListener('click', () => {
    if (rec) { try { rec.stop(); } catch (e) { /* stopped */ } return; }
    try { rec = new SR(); rec.lang = navigator.language || 'en-US'; rec.interimResults = true; b.classList.add('on'); b.setAttribute('aria-label', 'Stop listening');
      rec.onresult = (ev) => { let s = ''; for (const r of ev.results) s += r[0].transcript; inp.value = s.trim(); inp.dispatchEvent(new Event('input')); }; rec.onend = end;
      rec.onerror = (ev) => { end(); inp.placeholder = ev && ev.error === 'not-allowed' ? 'Microphone not allowed. Use the mic on your keyboard.' : 'Did not catch that. Try again.'; }; rec.start();
    } catch (e) { end(); }
  });
  return b;
}
function tools(E, el, S, o) {
  const { h, ui } = E, row = (ic, l, s, fn) => h('button', { type: 'button', class: 'pa-tool', onclick: fn }, ui.ico(ic), h('span', {}, h('b', { text: l }), h('small', { text: s })));
  el.append(row('checklist', 'Paste a list', 'Many at once, one a line', () => listSheet(E, { day: S.day })), row('layers', 'Templates', 'Things you set up again and again', () => tplSheet(E, S.day)), row('calplus', 'Calendar file', 'Bring one in, or send your plan out', () => icsSheet(E)));
}

/* ------------------------------------------------------------------ a list to look at before it is saved (paste, template) */
function listSheet(E, o) {
  const { C, ui, X, A, h, clear } = E, T0 = E.now(), S = { text: o.text || '', put: o.tpl ? 'day' : '', day: o.day && o.day >= T0.day ? o.day : T0.day, rows: null, edit: -1 };
  const T = () => { const t = E.now(); return S.day === t.day || !o.tpl ? { day: t.day, min: t.min, ms: t.ms } : { day: S.day, min: null, ms: t.ms }; };
  const read = () => { const t = T(), r = X.readList(S.text, t.day, t.min, { ms: S.day === E.now().day || !o.tpl ? t.ms : null, tasks: A.tasks, wake: A.st.prefs.wake }); S.rows = r.rows; S.cut = r.cut || r.skipped > 0; S.edit = -1; };
  if (S.text) read();
  const dayFor = () => (S.put === 'day' ? S.day : S.put === 'tom' ? C.addDays(E.now().day, 1) : S.put === 'today' ? E.now().day : '');
  const final = (r) => { const p = { ...r.p, tags: [...r.p.tags] }; if (!p.due && p.kind === 'task' && p.status !== 'someday' && dayFor()) { p.due = dayFor(); p.status = ''; } return p; };
  ui.sheet(o.tpl ? o.tpl.name : 'Paste a list', (b) => {
    const root = h('div', { class: 'plx-add' }), top = h('div', { class: 'pa-src' }), out = h('div', { class: 'pa-list' }), foot = h('div', { class: 'pa-foot' }); b.appendChild(root); root.append(top, out, foot);
    if (!o.tpl) { const ta = h('textarea', { rows: S.rows ? '3' : '7', maxlength: String(X.LIMITS.listChars), placeholder: 'Monday:\n- send the invoice 10am\n- gym 6pm 1h\n\nTuesday:\n- call the bank', 'aria-label': 'Your list, one thing a line' }); ta.value = S.text; let t = 0; ta.addEventListener('input', () => { S.text = ta.value; clearTimeout(t); t = setTimeout(() => { read(); draw(); }, 160); }); top.appendChild(ta); }
    else top.appendChild(h('label', { class: 'pa-f' }, h('span', { text: 'Starts on' }), h('input', { type: 'date', value: S.day, onchange: (e) => { if (C.validDay(e.target.value)) { S.day = e.target.value; read(); draw(); } } })));
    const draw = () => {
      clear(out); clear(foot); const rows = S.rows || []; if (!rows.length) { if (!o.tpl) out.appendChild(h('p', { class: 'pa-where', text: S.text.trim() ? 'Nothing in there reads like a task.' : 'Dates, times and lengths in a line are read. A day on its own line dates what is under it.' })); return; }
      const nToday = E.now().day, undated = rows.some((r) => !r.p.due && r.p.kind === 'task');
      if (undated && !o.tpl) out.appendChild(h('div', { class: 'pa-put' }, h('span', { text: 'Lines without a day' }), h('div', { class: 'pa-pick', role: 'group', 'aria-label': 'Lines without a day go to' }, [['', 'Inbox'], ['today', 'Today'], ['tom', 'Tomorrow']].map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(S.put === v), onclick: () => { S.put = v; draw(); } }, l)))));
      out.appendChild(h('ul', { class: 'pa-rows' }, rows.map((r, i) => {
        const p = final(r), meta = [...(p.kind !== 'task' ? [(KINDS.find((k) => k[0] === p.kind) || [])[1]] : []), ...C.describe(p, nToday).filter((x) => x !== 'Inbox'), p.checklist.length ? parts(p) : '', r.done ? 'ticked off already' : r.dup ? 'already in your plan' : ''].filter(Boolean).join(' · ');
        if (S.edit === i) { const e = h('input', { type: 'text', value: r.src, maxlength: '300', 'aria-label': 'Change this line', onchange: () => { const t = T(), q = X.parse(e.value, t.day, t.min, { ms: t.ms }); if (q.text) { q.checklist = q.checklist.length ? q.checklist : r.p.checklist; S.rows[i] = { on: true, p: q, src: e.value }; } S.edit = -1; draw(); }, onkeydown: (k) => { if (k.key === 'Enter') e.blur(); } }); setTimeout(() => e.focus(), 0); return h('li', { class: 'pa-r' }, e); }
        return h('li', { class: 'pa-r' + (r.on ? '' : ' off') }, tick(E, r.on, `Take: ${p.text}`, (v) => { r.on = v; draw(); }), h('button', { type: 'button', class: 'pa-rt', 'aria-label': `${p.text}. ${meta}. Change`, onclick: () => { S.edit = i; draw(); } }, h('b', { text: p.text }), meta ? h('small', { text: meta }) : null));
      })));
      if (S.cut) out.appendChild(h('p', { class: 'pa-where', text: `Only the first ${X.LIMITS.lines} lines are taken at a time.` }));
      const n = rows.filter((r) => r.on).length;
      foot.appendChild(h('button', { type: 'button', class: 'wc-btn', disabled: !n, onclick: () => {
        const t = E.now(); let k = 0, no = 0; for (const r of S.rows.filter((x) => x.on)) { const v = store(E, final(r), { day: S.day, over: {}, slot: -1 }, t); if (v) k++; else no++; }
        if (o.tpl) bump(E, o.tpl.id); if (!k) { ui.toast('Nothing was added'); return; } shown = null; ui.commit(`Added ${k} ${k === 1 ? 'entry' : 'entries'}${no ? ` (${no} did not fit)` : ''}`); ui.closeAll();
      } }, n ? `Add ${n}` : 'Nothing picked'));
      if (!o.tpl && rows.length > 1) foot.appendChild(h('button', { type: 'button', class: 'pa-link', onclick: () => editTpl(E, { name: '', lines: S.text }) }, 'Save as a template'));
    };
    draw(); if (!S.text && !o.tpl) setTimeout(() => { const t = root.querySelector('textarea'); if (t) t.focus(); }, 80);
  });
}
const tick = (E, on, label, fn) => E.h('button', { type: 'button', class: 'pa-tick' + (on ? ' on' : ''), role: 'checkbox', 'aria-checked': String(!!on), 'aria-label': label, onclick: () => fn(!on) }, E.h('i', {}, E.ui.icon('check')));

/* ------------------------------------------------------------------ templates */
const tplAll = (E) => { const v = E.box.get() || {}, off = new Set(Array.isArray(v.off) ? v.off : []); return [...E.X.normTemplates(v.tpl), ...E.X.STARTERS.filter((s) => !off.has(s.id)).map((s) => ({ ...s, starter: true, used: 0 }))].sort((a, b) => b.used - a.used); };
function tplSave(E, fn) { const v = E.box.get() || {}, o = { tpl: E.X.normTemplates(v.tpl), off: Array.isArray(v.off) ? v.off.slice(0, 20) : [] }; fn(o); E.box.set(o); }
function bump(E, id) { tplSave(E, (v) => { const t = v.tpl.find((x) => x.id === id); if (t) t.used = (t.used || 0) + 1; }); }
function tplSheet(E, day) {
  const { C, ui, X, A, h } = E;
  ui.sheet('Templates', (b) => {
    const T = E.now(), root = h('div', { class: 'plx-add' }), all = tplAll(E); b.appendChild(root); const d = day && day >= T.day ? day : T.day, left = X.linesOfDay(A.tasks, d);
    if (all.length) root.appendChild(h('ul', { class: 'pa-rows' }, all.map((t) => { const n = t.lines.split('\n').filter((l) => l.trim()).length;
      return h('li', { class: 'pa-r' }, h('button', { type: 'button', class: 'pa-rt', onclick: () => listSheet(E, { tpl: t, text: t.lines, day: d }) }, h('b', { text: t.name }), h('small', { text: `${n} ${n === 1 ? 'thing' : 'things'}${t.starter ? ' · an example to start from' : ''}` })), h('button', { type: 'button', class: 'pa-ico', 'aria-label': 'Change ' + t.name, onclick: () => editTpl(E, t) }, ui.icon('pen'))); })));
    root.appendChild(h('div', { class: 'pa-foot' }, h('button', { type: 'button', class: 'wc-btn soft', onclick: () => editTpl(E, { name: '', lines: '' }) }, 'New template'), left ? h('button', { type: 'button', class: 'pa-link', onclick: () => editTpl(E, { name: '', lines: left }) }, `Make one from ${C.dayWordLc(d, T.day)}'s tasks`) : null));
  });
}
function editTpl(E, t) {
  const { ui, C, h } = E;
  ui.sheet(t.id ? 'Change template' : 'New template', (b) => {
    const name = h('input', { type: 'text', maxlength: '60', value: t.name, placeholder: 'Trip, new client, Sunday reset', 'aria-label': 'Name' }), ta = h('textarea', { rows: '8', maxlength: '6000', placeholder: 'Pack 45 min\nCheck in tomorrow 9am\nPay the bill in 3 days', 'aria-label': 'One thing a line' }); ta.value = t.lines;
    b.appendChild(h('div', { class: 'plx-add' }, h('label', { class: 'pa-f' }, h('span', { text: 'Name' }), name), h('label', { class: 'pa-f' }, h('span', { text: 'One thing a line. "Tomorrow" and "in 3 days" count from the day you start it.' }), ta),
      h('div', { class: 'pa-foot' }, h('button', { type: 'button', class: 'wc-btn', onclick: () => {
        const n = C.clip(name.value, 60); if (!n || !ta.value.trim()) { (n ? ta : name).focus(); return; }
        tplSave(E, (v) => { if (t.starter) v.off.push(t.id); const x = v.tpl.find((y) => y.id === t.id); if (x) { x.name = n; x.lines = ta.value; } else v.tpl.unshift({ id: C.newId('tp'), name: n, lines: ta.value, used: 0 }); }); ui.closeSheet();
      } }, 'Save template'), t.id ? h('button', { type: 'button', class: 'pa-link bad', onclick: () => { tplSave(E, (v) => { if (t.starter) v.off.push(t.id); v.tpl = v.tpl.filter((y) => y.id !== t.id); }); ui.closeSheet(); } }, t.starter ? 'Hide this example' : 'Delete it') : null)));
  });
}

/* ------------------------------------------------------------------ a calendar file: in (look first, then take) and out */
function icsSheet(E, text) {
  const { C, ui, X, A, h, clear } = E, S = { r: null, past: false };
  const read = (t) => { S.r = X.readIcs(t, E.now().day, { events: A.st.events, tasks: A.tasks }); };
  if (text) read(text);
  ui.sheet('Calendar file', (b) => {
    const root = h('div', { class: 'plx-add' }); b.appendChild(root);
    const draw = () => {
      clear(root); const T = E.now(), r = S.r;
      const file = h('input', { type: 'file', accept: '.ics,text/calendar', class: 'vh', id: 'plxIcs', 'aria-label': 'Choose a calendar file', onchange: () => { const f = file.files && file.files[0]; if (!f) return; if (f.size > X.LIMITS.icsBytes) { S.r = { ok: false, why: 'That file is too big (over 2 MB). Export a shorter time from your calendar.', rows: [] }; draw(); return; } const rd = new FileReader(); rd.onload = () => { read(String(rd.result || '')); draw(); }; rd.onerror = () => { S.r = { ok: false, why: 'That file could not be opened.', rows: [] }; draw(); }; rd.readAsText(f); } });
      if (!r || !r.ok) {
        root.append(h('section', { class: 'pa-part' }, h('h3', { text: 'Bring one in' }), h('p', { class: 'pa-where', text: 'A .ics file from Google, Apple or an invitation. You see every event first; nothing is added until you say so.' }), r && !r.ok ? h('p', { class: 'pa-warn', role: 'alert', text: r.why }) : null, h('label', { class: 'wc-btn soft', for: 'plxIcs' }, 'Choose a file'), file));
        const O = S.out || (S.out = { span: '30', tasks: true }), set = (k, v) => { O[k] = v; draw(); }, to = O.span ? C.addDays(T.day, Number(O.span) - 1) : '', w = X.writeIcs(A.st, A.tasks, { from: T.day, to, tasks: O.tasks, tz: zone(), ms: T.ms }), n = w.events + w.tasks;
        root.append(h('section', { class: 'pa-part' }, h('h3', { text: 'Send your plan out' }), h('div', { class: 'pa-pick', role: 'group', 'aria-label': 'How far' }, [['7', '7 days'], ['30', '30 days'], ['', 'Everything ahead']].map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(O.span === v), onclick: () => set('span', v) }, l))),
          h('div', { class: 'pa-line' }, tick(E, O.tasks, 'Also tasks with a day', (v) => set('tasks', v)), h('span', { text: 'Also tasks with a day' })),
          h('button', { type: 'button', class: 'wc-btn soft', disabled: !n, onclick: () => share(E, w.text, `planner-${T.day}.ics`) }, n ? `Make the file (${w.events} ${w.events === 1 ? 'event' : 'events'}${O.tasks ? `, ${w.tasks} ${w.tasks === 1 ? 'task' : 'tasks'}` : ''})` : 'Nothing ahead to send'),
          h('p', { class: 'pa-where', text: 'Open it in your phone\'s calendar. It is a copy: later changes here do not follow.' })));
        return;
      }
      const now = r.rows.filter((x) => !x.past), old = r.rows.filter((x) => x.past), n = r.rows.filter((x) => x.on).length;
      const line = (x) => h('li', { class: 'pa-r' + (x.on ? '' : ' off') }, tick(E, x.on, `Take: ${x.title}`, (v) => { x.on = v; draw(); }), h('div', { class: 'pa-rt' }, h('b', { text: x.title }), h('small', { text: [x.day ? C.dayWord(x.day, T.day) + (Math.abs(C.daysBetween(T.day, x.day)) > 300 ? ' ' + x.day.slice(0, 4) : '') : 'No day', x.start ? C.fmtTime(x.start) : x.kind === 'event' ? 'all day' : '', x.words, x.kind === 'task' ? 'task' : '', x.dup ? 'already in your plan' : ''].filter(Boolean).join(' · ') }), x.note ? h('small', { class: 'pa-note', text: x.note }) : null));
      const all = now.length > 0 && now.every((x) => x.on || x.dup);
      root.append(h('div', { class: 'pa-line sp' }, h('b', { text: `${now.length} ahead${old.length ? `, ${old.length} past` : ''}` }), now.length ? h('button', { type: 'button', class: 'pa-link', onclick: () => { for (const x of now) x.on = !all && !x.dup; draw(); } }, all ? 'Pick none' : 'Pick all') : null), h('ul', { class: 'pa-rows' }, now.map(line)));
      if (old.length) root.append(h('button', { type: 'button', class: 'pa-link', 'aria-expanded': String(S.past), onclick: () => { S.past = !S.past; draw(); } }, S.past ? 'Hide the past ones' : `Show ${old.length} past`), S.past ? h('ul', { class: 'pa-rows' }, old.map(line)) : '');
      const say = [r.cut ? `Only the first ${X.LIMITS.icsRows} are listed.` : '', r.bad ? `${r.bad} could not be read.` : '', r.cancelled ? `${r.cancelled} cancelled, left out.` : '', r.zones.length ? `Unknown time zone (${C.clip(r.zones[0], 40)}): those times are taken as they stand.` : ''].filter(Boolean).join(' '); if (say) root.appendChild(h('p', { class: 'pa-where', text: say }));
      root.appendChild(h('div', { class: 'pa-foot' }, h('button', { type: 'button', class: 'wc-btn', disabled: !n, onclick: () => take(r) }, n ? `Add ${n}` : 'Nothing picked'), h('button', { type: 'button', class: 'pa-link', onclick: () => { S.r = null; draw(); } }, 'Another file')));
    };
    const take = (r) => {
      const ev = r.rows.filter((x) => x.on && x.kind === 'event'), many = ev.reduce((a, x) => a + x.all.length, 0), tk = r.rows.filter((x) => x.on && x.kind === 'task'), T = E.now();
      if (A.st.events.length + many > C.MAX.events || A.tasks.length + tk.length > C.MAX.tasks) { S.r = { ok: false, why: `Your plan holds ${C.MAX.events} events and has ${A.st.events.length}. Pick fewer.`, rows: [] }; draw(); return; }
      const used = new Set(A.st.events.map((e) => e.id)); for (const x of ev) for (const y of x.all) { const e = C.normEvent({ ...y, id: '' }, used); if (e) A.st.events.push(e); } for (const x of tk) { const t = C.makeTask(x.p, T.ms); if (t) A.tasks.push(t); }
      shown = null; ui.commit(`Added ${ev.length + tk.length} from the file`); ui.closeAll();
    };
    draw();
  });
}
const zone = () => { try { return Intl.DateTimeFormat().resolvedOptions().timeZone; } catch (e) { return ''; } };
async function share(E, text, name) {
  const blob = new Blob([text], { type: 'text/calendar' });
  try { const f = new File([blob], name, { type: 'text/calendar' }); if (matchMedia('(pointer: coarse)').matches && navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  const a = E.h('a', { href: URL.createObjectURL(blob), download: name }); document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
}

/* ------------------------------------------------------------------ the two doors */
const fresh = (day, text) => ({ text: text || '', keep: [], over: {}, kind: '', edit: '', day: day || '', slot: null, hint: seen++ });
let seen = Math.floor(Date.now() / 36e5) % TASKS.length;
/** the sheet behind the page's Add button */
export function openAdd(api, day, opts) {
  const E = env(api), o = opts || {}; shown = fresh(day, o.text); if (o.kind) shown.kind = o.kind; const S = shown; let box = null;
  E.ui.sheet('Add', (b) => { const root = E.h('div', { class: 'plx-add main' }); b.appendChild(root); const x = addBox(E, root, S, { full: o.full }); box = x; });
  if (box) box.focus();   // inside the tap itself, so the iPhone keyboard comes up
}
/** the same reader for the page's smaller add fields: const p = readLine(C)(text, day, min, { status }) */
export const readLine = (C) => { if (!coreOf.has(C)) coreOf.set(C, makeCore(C)); return coreOf.get(C).readLine; };
let live = null;
export default {
  id: 'add', title: 'Add anything', line: 'Type or say it, paste a list, bring in a calendar file', slots: [], order: 5,
  async mount() {}, update() { if (live && live.el.isConnected && !(document.activeElement && live.el.contains(document.activeElement))) live.x.draw(); }, unmount() { live = null; },
  async page(el, api) {
    const E = env(api), words = String(api.path || new URLSearchParams(api.query || location.hash.split('?')[1] || '').get('text') || ''), S = fresh('', words.slice(0, 300)), root = E.h('div', { class: 'plx-add page' });
    el.appendChild(root); const card = E.h('section', { class: 'pa-card' }); root.appendChild(card); live = { el: root, x: addBox(E, card, S, { page: true }) };
    if (words) { try { history.replaceState(null, '', '#x/add'); } catch (e) { /* file:// */ } }
  },
};
