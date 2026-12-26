/* PROJECT MOMENTUM, restyled for WEEKLY COMMAND (wc-depts 2026-12-14: More > Calendar calls renderCal(root, { bare: true }); the shell's header
 * names the page): the calendar (day, 3 days, week, month, agenda), events, and the planning sheets (plan my day, re-plan missed).
 * Calendars: his own (work, business, personal, fitness, trading) + read-only ones from real sources: economic news (the bot's high-impact
 * US calendar, nq/news_week.json), the NQ cash session (trading hours), deadlines (his tasks / projects / goals + the MFFU 7-day rule). */
import * as C from './plancore.js?v=7';
import { A, h, clear, now, btn, iconBtn, field, select, seg, sheet, closeSheet, closeAll, repaintSheet, commit, save, snap, openTask, toast, localEpoch, icon, lsGet } from './planui.js?v=9';

const COLOR = (k) => `var(--c-${k})`;
const off = (cal) => A.st.prefs.calsOff.includes(cal);
let cur = '', mSel = '', curOf = '';   // curOf = the today the calendar was last drawn on

/* ------------------------------------------------------------------ the real outside sources */
export function econInfo() {
  const E = A.econ; if (!E || !Array.isArray(E.events)) return { ok: false, text: 'Economic news: not loaded (nq/news_week.json).' };
  const T = now(), age = E.built && C.validDay(E.built) ? C.daysBetween(E.built, T.day) : null;
  return { ok: true, built: E.built, to: E.to, age, text: `Economic news: the bot's high-impact US calendar, built ${E.built ? C.dayShort(E.built) : '?'}${age != null && age > 7 ? ` (${age} days old)` : ''}, covers to ${E.to ? C.dayShort(E.to) : '?'}. Times shown in your phone's time.` };
}
function econOn(day) {
  const E = A.econ, out = []; if (!E || !Array.isArray(E.events)) return out;
  for (const e of E.events) {
    if (!e || !C.validDay(e.date) || !C.hmOk(e.time)) continue;
    const L = C.etToLocal(e.date, e.time); if (L.day !== day) continue;
    out.push({ start: L.time, end: C.toHm(C.toMin(L.time) + 30), title: String(e.title || '').replace(/^FOMC\b/, 'Fed').slice(0, 120), cal: 'economic', kind: 'econ', sub: `${C.fmtTime(e.time)} New York · big news · prices can jump`, info: e });
  }
  return out;
}
function marketOn(day) {
  const w = C.dow(day); if (w === 0 || w === 6) return [];
  const a = C.etToLocal(day, '09:30'), b = C.etToLocal(day, '16:00'); if (a.day !== day) return [];
  return [{ start: a.time, end: b.day === day ? b.time : '23:59', title: 'NQ cash session · bots on watch', cal: 'trading', kind: 'market', bg: true, sub: 'regular hours (holidays not checked) · the bots trade on their own' }];
}
function k7On(day) {
  const M = A.M; if (!M || !Array.isArray(M.events)) return [];
  return M.events.filter((e) => e.kind === 'own' && e.date).map((e) => { const L = C.etToLocal(e.date, e.time || '16:00'); return L.day === day ? { start: L.time, end: C.toHm(C.toMin(L.time) + 30), title: e.title, cal: 'deadlines', kind: 'k7', sub: 'From the PC report (MFFU 7-day rule)' } : null; }).filter(Boolean);
}
/* Google (day-1219-google): the read-only 'Google' calendar comes from the 1-hour title + time cache that personal_google.js fills on the Personal
 * page ('ren.personal.google.events'; titles and times only). Nothing is fetched here; an expired or odd cache shows nothing. */
let gRaw = null, gList = [];
function googleEvents() {
  const raw = lsGet('ren.personal.google.events');
  if (raw === gRaw) return gList; gRaw = raw; gList = [];
  try {
    const j = JSON.parse(raw || 'null'); if (!j || !Array.isArray(j.events) || typeof j.at !== 'number' || Date.now() - j.at > 3600 * 1000 || j.at > Date.now() + 60000) return gList;
    for (const e of j.events.slice(0, 600)) if (e && typeof e.t === 'string' && typeof e.s === 'string' && typeof e.e === 'string') gList.push({ t: e.t.slice(0, 120), s: e.s, e: e.e, ad: e.ad === true });
  } catch (err) { gList = []; }
  return gList;
}
const lday = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const lhm = (d) => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
function googleOn(day) {
  const timed = [], allDay = [], G = { title: '', cal: 'google', kind: 'google', sub: 'From your Google calendar (read only)' };
  for (const e of googleEvents()) {
    if (e.ad) { if (C.validDay(e.s) && C.validDay(e.e) && e.s <= day && e.e > day) allDay.push({ title: e.t, cal: 'google', kind: 'google', sub: 'From your Google calendar (read only)' }); continue; }
    const s = new Date(e.s), en = new Date(e.e); if (isNaN(s) || isNaN(en)) continue;
    if (lday(s) < day && lday(en) >= day && (lday(en) > day || lhm(en) > '00:00')) { timed.push({ ...G, title: e.t, start: '00:00', end: lday(en) === day ? lhm(en) : '23:59', cont: true }); continue; }   // it began the day before
    if (lday(s) !== day) continue;
    timed.push({ start: lhm(s), end: lday(en) === day && en > s ? lhm(en) : lday(en) === day ? C.toHm(Math.min(1439, C.toMin(lhm(s)) + 30)) : '23:59', title: e.t, cal: 'google', kind: 'google', sub: 'From your Google calendar (read only)' });
  }
  return { timed, allDay };
}
/** the clock shows it at this time that day: 2:30 AM on the night the clocks go forward does not exist and rings at 3:30 */
const real = (day, hm) => lhm(new Date(localEpoch(day, hm)));
/** everything on a day: { timed: [...], allDay: [...] }. opts.today: the Today screen (task due dates stay in its lists, fixed blocks shown) */
export function itemsFor(day, opts) {
  const o = opts || {}, T = now(), timed = [], allDay = [], st = A.st;
  for (const e of C.expand(st.events, day, day)) {
    if (off(e.cal)) continue;
    const it = { id: e.id, occ: e.from || day, cont: !!e.cont, ends: e.ends || '', title: e.title, cal: e.cal, kind: 'event', color: e.color, loc: e.loc, sub: [e.loc, e.repeat !== 'none' ? '↻' : '', e.remind ? `reminder ${C.REMINDS.find((r) => r[0] === e.remind)[1]}` : ''].filter(Boolean).join(' · '), busy: true };
    if (e.start) { const s = real(day, e.start), z = e.end ? real(day, e.end) : C.toHm(Math.min(1439, C.toMin(s) + 60)); timed.push({ ...it, start: s, end: z > s ? z : C.toHm(Math.min(1439, C.toMin(s) + 30)) }); } else allDay.push(it);
  }
  if (o.fixed !== false) for (const f of C.fixedOn(st.prefs.fixed, day)) timed.push({ start: C.toHm(f.s), end: f.e >= 1440 ? '23:59' : C.toHm(f.e), title: f.label, kind: 'fixed', cal: 'fixed', bg: true, busy: true, sub: 'fixed commitment' });
  if (!off('google')) { const g = googleOn(day); timed.push(...g.timed); allDay.push(...g.allDay); }
  if (!off('economic')) timed.push(...econOn(day));
  if (!off('trading')) timed.push(...marketOn(day));
  if (!off('deadlines')) {
    timed.push(...k7On(day));
    for (const p of st.projects) if (p.deadline === day && p.status !== 'archived' && p.status !== 'done') allDay.push({ title: `Project due: ${p.name}`, cal: 'deadlines', kind: 'project', id: p.id });
    for (const g of st.goals) if (g.deadline === day && !g.archived && !g.done) allDay.push({ title: `Goal deadline: ${g.title}`, cal: 'deadlines', kind: 'goal', id: g.id });
    for (const p of st.projects) for (const m of p.milestones) if (m.due === day && !m.done && p.status !== 'archived') allDay.push({ title: `Milestone: ${m.text}`, cal: 'deadlines', kind: 'project', id: p.id });
    if (!o.today) for (const t of A.tasks) if (!t.done && t.due === day && !t.time) allDay.push({ title: `Due: ${t.text}`, cal: 'deadlines', kind: 'task', id: t.id });
  }
  for (const t of A.tasks) {
    if (t.due === day && t.time && !(t.done && !o.today)) timed.push({ id: t.id, start: real(day, t.time), end: C.toHm(Math.min(1439, C.toMin(real(day, t.time)) + (t.est || st.prefs.defEst))), title: t.text, kind: 'task', cal: 'personal', done: t.done, busy: true, sub: t.done ? 'done' : 'task' });
    else if (t.block && t.block.day === day && (!t.done || o.today)) timed.push({ id: t.id, start: t.block.start, end: t.block.end, title: t.text, kind: 'block', cal: 'personal', done: t.done, busy: true, sub: t.done ? 'done' : 'planned block (yours to move)', missed: !t.done && (day < T.day || (day === T.day && C.toMin(t.block.end) <= T.min)) });
  }
  timed.sort((a, b) => a.start.localeCompare(b.start) || (a.bg ? -1 : 1));
  return { timed, allDay };
}
export function openItem(it) {
  if (it.kind === 'event') return openEvent(it.id, null, it.occ);
  if (it.kind === 'task' || it.kind === 'block') return openTask(it.id);
  if (it.kind === 'project' && A.openProject) return A.openProject(it.id);
  if (it.kind === 'goal' && A.openGoal) return A.openGoal(it.id);
  if (it.kind === 'fixed') return A.go('settings');
  sheet(it.title, (b) => {
    b.appendChild(h('p', { class: 'lead', text: `${C.fmtTime(it.start)} (your phone's time) · ${it.sub || ''}` }));
    if (it.kind === 'google') b.appendChild(h('p', { class: 'src', text: 'From your own Google Calendar, read only. Connect on the Personal page; the title and time are kept on this phone for one hour.' }), h('a', { class: 'btn soft', href: 'personal.html' }, 'Open Personal'));
    if (it.kind === 'econ') b.appendChild(h('p', { class: 'src', text: econInfo().text }));
    if (it.kind === 'market') b.appendChild(h('p', { class: 'src', text: 'Shown so you can plan around the session. It does not block your free time: the bots trade on their own.' }));
    if (it.kind === 'k7') b.appendChild(h('p', { class: 'src', text: 'From the live PC report (renaissance/ren-live.js). Open the MFFU center for the accounts.' }), h('a', { class: 'btn soft', href: 'mffu.html' }, 'Open the MFFU center'));
  });
}

/* ------------------------------------------------------------------ the event editor */
const OWN = C.CALS.filter((c) => c.own).map((c) => [c.id, c.label]);
const SW = [['', 'Calendar'], ['sage', 'Sage'], ['slate', 'Slate'], ['lilac', 'Lilac'], ['apricot', 'Apricot'], ['ochre', 'Ochre'], ['rose', 'Rose']];
export function openEvent(id, preset, occ) {
  const old = id ? A.st.events.find((e) => e.id === id) : null; if (id && !old) return;
  const T = now(), d = old ? { ...old } : { title: '', cal: 'personal', day: (preset && preset.day) || T.day, start: (preset && preset.start) || '', end: '', repeat: 'none', until: '', ex: [], remind: 0, loc: '', note: '', color: '', after: '' };
  if (!old && d.start && !d.end) d.end = C.toHm(Math.min(1439, C.toMin(d.start) + 60));
  sheet(old ? 'Event' : 'New event', (b) => {
    const f = {};
    f.title = h('input', { type: 'text', maxlength: '200', value: d.title, placeholder: 'What is it?', 'aria-label': 'Title', style: 'font-size:17px' });
    b.appendChild(f.title);
    f.cal = select(OWN, d.cal); f.day = h('input', { type: 'date', value: d.day });
    b.appendChild(h('div', { class: 'f2' }, field('Calendar', f.cal), field('Date', f.day)));
    f.all = h('input', { type: 'checkbox', checked: !d.start });
    f.start = h('input', { type: 'time', value: d.start || '09:00' }); f.end = h('input', { type: 'time', value: d.end || '10:00' });
    const nxt = h('span', { class: 'ev-next', 'aria-live': 'polite' }), times = h('div', { class: 'f2', hidden: !d.start }, field('Starts', f.start), field('Ends', f.end), nxt);
    const over = () => { nxt.textContent = f.start.value && f.end.value && f.end.value < f.start.value ? 'Ends the next day' : ''; }; over(); f.start.addEventListener('input', over); f.end.addEventListener('input', over);
    f.all.addEventListener('change', () => { times.hidden = f.all.checked; });
    b.appendChild(h('label', { class: 'ck' }, f.all, 'All day'), times);
    f.repeat = select(C.REPEATS, d.repeat); f.until = h('input', { type: 'date', value: d.until });
    const until = field('Repeat until (optional)', f.until); until.hidden = d.repeat === 'none';
    f.repeat.addEventListener('change', () => { until.hidden = f.repeat.value === 'none'; });
    b.appendChild(h('div', { class: 'f2' }, field('Repeat', f.repeat), field('Reminder', (f.remind = select(C.REMINDS, d.remind)))), until);
    b.appendChild(h('p', { class: 'hint', text: 'Reminders show while the Planner is open on this phone (in-page, and as a notification if you allow alerts in More, Settings). There is no server push yet.' }));
    f.loc = h('input', { type: 'text', maxlength: '120', value: d.loc, placeholder: 'Address, room or link' }); b.appendChild(field('Location', f.loc));
    f.note = h('textarea', { rows: '3', maxlength: '1000', value: d.note }); b.appendChild(field('Notes', f.note));
    let color = d.color; const sw = h('div', { class: 'swatches', role: 'group', 'aria-label': 'Color' });
    const paintSw = () => { clear(sw); for (const [k, l] of SW) { const x = h('button', { type: 'button', class: k ? '' : 'none', 'aria-label': l, 'aria-pressed': String(color === k), onclick: () => { color = k; paintSw(); } }, k ? '' : 'Auto'); if (k) x.style.setProperty('--c', COLOR(k)); sw.appendChild(x); } };
    paintSw(); b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Color' }), sw));
    const others = A.st.events.filter((e) => e.id !== id).map((e) => [e.id, `${e.title} (${e.repeat !== 'none' ? 'repeats' : C.dayShort(e.day)}${e.start ? ' ' + C.fmtTime(e.start) : ''})`]);
    f.after = select([['', 'No link'], ...others], d.after); b.appendChild(field('Starts after (a simple link)', f.after));
    if (old) { const cf = C.afterConflicts(A.st.events, occ || old.day).filter((x) => x.id === old.id); if (cf.length) b.appendChild(h('p', { class: 'chip warn', text: cf[0].text })); }
    const saveIt = () => {
      const o = { ...d, title: f.title.value, cal: f.cal.value, day: f.day.value, start: f.all.checked ? '' : f.start.value, end: f.all.checked ? '' : f.end.value, repeat: f.repeat.value, until: f.until.value,
        remind: Number(f.remind.value), loc: f.loc.value, note: f.note.value, color, after: f.after.value, id: old ? old.id : '' };
      if (!o.title.trim()) { f.title.focus(); toast('Give it a title'); return; }
      if (o.start && o.end === o.start) { toast('It ends when it starts: pick another end'); return; }
      const e = C.normEvent(o); if (!e) { toast('Pick a valid date'); return; }
      const undo = snap();
      if (old) A.st.events = A.st.events.map((x) => (x.id === old.id ? e : x)); else A.st.events.push(e);
      if (e.remind && A.st.prefs.notify && 'Notification' in window && Notification.permission === 'default') toast('Allow alerts in More, Settings to get reminders as notifications');
      closeSheet(); commit(old ? 'Event saved' : `Added to ${C.dayWordLc(e.day, T.day)}`, undo);
    };
    const foot = h('div', { class: 'sh-foot' }, btn(old ? 'Save' : 'Add event', saveIt, 'pri'));
    if (old) {
      if (old.repeat !== 'none' && occ) foot.appendChild(btn('Delete this one', () => { const undo = snap(); old.ex.push(occ); closeSheet(); commit('This one removed', undo); }, 'danger'));
      foot.appendChild(btn(old.repeat !== 'none' ? 'Delete all' : 'Delete', () => { const undo = snap(); A.st.events = A.st.events.filter((x) => x.id !== old.id); for (const x of A.st.events) if (x.after === old.id) x.after = ''; closeSheet(); commit('Event deleted', undo); }, 'danger'));
    }
    b.appendChild(foot);
  });
}

/* ------------------------------------------------------------------ plan my day / re-plan */
export function openPlan(day0) {
  let day = day0 || now().day, fill = true;
  sheet('Plan my day', (b) => {
    const T = now(); if (day < T.day) day = T.day;
    const r = C.planDay(day, A.st, A.tasks, T.day, T.min, { fill }), byId = C.byIdMap(A.tasks), P = A.st.prefs;
    b.appendChild(seg([[T.day, 'Today'], [C.addDays(T.day, 1), 'Tomorrow']], day, (v) => { day = v; repaintSheet(); }, 'Day to plan'));
    const fx = C.fixedOn(P.fixed, day).map((f) => `${f.label} ${C.fmtTime(C.toHm(f.s))}–${C.fmtTime(C.toHm(f.e % 1440))}`);
    b.appendChild(h('p', { class: 'lead' }, `Planning ${C.fmtTime(r.from)} – ${C.fmtTime(r.to)}${P.daySet ? '' : ' (default day: set yours in More, Settings)'}. `, fx.length ? `Fixed: ${fx.join(', ')}. ` : 'No fixed commitments entered. ', 'Appointments and fixed times are never moved.'));
    b.appendChild(h('label', { class: 'ck' }, h('input', { type: 'checkbox', checked: fill, onchange: (e) => { fill = e.target.checked; repaintSheet(); } }), 'Also fill free time with tasks due this week'));
    if (r.blocks.length) {
      b.appendChild(h('ul', { class: 'prop' }, r.blocks.map((x) => h('li', {}, h('span', { class: 'tm' }, C.fmtTime(x.start), h('br'), h('small', { text: 'to ' + C.fmtTime(x.end) })), h('div', {}, h('b', { text: byId.get(x.id).text }), h('small', { text: x.why }))))));
    } else b.appendChild(h('p', { class: 'empty', text: `Nothing to plan for ${C.dayWordLc(day, T.day)}: no open task due by then without a set time. Give tasks a date (or put them on Today) and an estimate like 30m, and they show up here.` }));
    if (r.unplaced.length) b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Not placed' }), h('ul', { class: 'mini' }, r.unplaced.map((u) => h('li', {}, h('span', {}, byId.get(u.id).text, h('small', { text: u.why })))))));
    b.appendChild(h('p', { class: 'hint', text: `${C.fmtDur(r.free)} stays free after this plan. Rules: pinned, overdue, due, then priority; high-focus tasks go in your ${P.peak} hours; ${P.buffer} min between blocks.` }));
    b.appendChild(h('div', { class: 'sh-foot' }, btn(`Accept plan${r.blocks.length ? ` (${r.blocks.length})` : ''}`, () => {
      if (!r.blocks.length) { closeSheet(); return; }
      const undo = snap(); C.applyBlocks(A.tasks, r.blocks.map((x) => ({ id: x.id, day, start: x.start, end: x.end })), T.ms); closeAll(); commit(`Planned ${r.blocks.length} task${r.blocks.length === 1 ? '' : 's'}`, undo);
    }, 'pri', { disabled: !r.blocks.length }), btn('Not now', () => closeSheet())));
  });
}
export function openReplan() {
  sheet('Re-plan missed blocks', (b) => {
    const T = now(), rows = C.replan(A.st, A.tasks, T.day, T.min), byId = C.byIdMap(A.tasks), pick = new Set(rows.filter((r) => r.to).map((r) => r.id));
    if (!rows.length) { b.appendChild(h('p', { class: 'empty', text: 'No missed blocks. Nice.' })); return; }
    b.appendChild(h('p', { class: 'lead', text: 'These planned blocks passed and the task is not done. Here is where they could go. Nothing moves until you apply; appointments never move.' }));
    b.appendChild(h('ul', { class: 'mini' }, rows.map((r) => h('li', {},
      h('input', { type: 'checkbox', checked: !!r.to, disabled: !r.to, 'aria-label': 'Move ' + byId.get(r.id).text, style: 'width:22px;height:22px;accent-color:var(--sage)', onchange: (e) => { if (e.target.checked) pick.add(r.id); else pick.delete(r.id); } }),
      h('span', {}, byId.get(r.id).text, h('small', { text: `${C.dayWord(r.from.day, T.day)} ${C.fmtTime(r.from.start)} → ${r.to ? `${C.dayWord(r.to.day, T.day)} ${C.fmtTime(r.to.start)}–${C.fmtTime(r.to.end)}` : r.why}` }))))));
    b.appendChild(h('div', { class: 'sh-foot' }, btn('Apply selected', () => {
      const undo = snap(), sel = rows.filter((r) => r.to && pick.has(r.id)).map((r) => ({ id: r.id, ...r.to }));
      C.applyBlocks(A.tasks, sel, T.ms); closeAll(); commit(`Moved ${sel.length} block${sel.length === 1 ? '' : 's'}`, undo);
    }, 'pri'), btn('Clear their blocks', () => { const undo = snap(); for (const r of rows) { const t = byId.get(r.id); if (t) { t.block = null; C.hist(t, 'unplanned', 'missed', T.ms); } } closeAll(); commit('Blocks cleared; the tasks stay on your list', undo); })));
  });
}

/* ------------------------------------------------------------------ the calendar view */
function gridView(root, days, T, weekMode) {
  const P = A.st.prefs, W = C.dayWindow(P), hh = weekMode ? 44 : 52, ppm = hh / 60, n = days.length;
  const all = days.map((d) => itemsFor(d));
  let lo = W.wake, hi = W.sleep;
  for (const it of all) for (const x of it.timed) if (!x.bg || x.kind === 'fixed') { lo = Math.min(lo, C.toMin(x.start)); hi = Math.max(hi, C.toMin(x.end) || C.toMin(x.start) + 30); }
  const H0 = Math.max(0, Math.floor(lo / 60)), H1 = Math.min(24, Math.max(H0 + 4, Math.ceil(hi / 60))), top = (m) => (m - H0 * 60) * ppm;
  const head = h('div', { class: 'chead', style: `--n:${n}` }, h('span'));
  days.forEach((d) => head.appendChild(h('button', { type: 'button', class: d === T.day ? 'today' : '', 'aria-label': C.dayLong(d), onclick: () => { cur = d; A.st.prefs.calView = 'day'; save(); A.render(); } }, C.WD[C.dow(d)], h('b', { text: String(Number(d.slice(8))) }))));
  const ad = h('div', { class: 'cad', style: `--n:${n}` }, h('div', { text: 'all day' }));
  let anyAll = false;
  all.forEach((it, i) => {
    const cell = h('div'); const show = weekMode ? 2 : 4;
    it.allDay.slice(0, show).forEach((x) => { anyAll = true; const bt = h('button', { type: 'button', onclick: () => openItem(x), title: x.title }, x.title); bt.style.setProperty('--c', COLOR(x.color || x.cal)); cell.appendChild(bt); });
    if (it.allDay.length > show) { anyAll = true; cell.appendChild(h('button', { type: 'button', onclick: () => { cur = days[i]; A.st.prefs.calView = 'agenda'; save(); A.render(); } }, `+${it.allDay.length - show}`)); }
    ad.appendChild(cell);
  });
  const grid = h('div', { class: 'cgrid', style: `--n:${n};--hh:${hh}px;height:${(H1 - H0) * hh}px` });
  const hrs = h('div', { class: 'hrs' }); for (let H = H0 + 1; H < H1; H++) { const s = h('span', { text: `${H % 12 || 12}${H < 12 ? 'a' : 'p'}` }); s.style.top = (H - H0) * hh + 'px'; hrs.appendChild(s); }
  grid.appendChild(hrs);
  days.forEach((d, i) => {
    const col = h('div', { class: 'col' + (d === T.day ? ' today' : '') });
    for (let H = H0; H < H1; H++) {
      const s = h('button', { type: 'button', class: 'slot', 'aria-label': weekMode ? `Open ${C.dayShort(d)}` : `New event ${C.dayShort(d)} ${C.fmtTime(C.toHm(H * 60))}`, onclick: () => { if (weekMode) { cur = d; A.st.prefs.calView = 'day'; save(); A.render(); } else openEvent(null, { day: d, start: C.toHm(H * 60) }); } });
      s.style.top = (H - H0) * hh + 'px'; col.appendChild(s);
    }
    /* lanes: overlapping items share the width */
    const items = all[i].timed.map((x) => ({ x, s: C.toMin(x.start), e: Math.max(C.toMin(x.end) || 0, C.toMin(x.start) + (x.bg ? 1 : 46 / ppm)) })).filter((y) => y.e > H0 * 60 && y.s < H1 * 60);
    const fg = items.filter((y) => !y.x.bg), lanes = [];
    fg.forEach((y) => { let k = lanes.findIndex((end) => end <= y.s); if (k < 0) { k = lanes.length; lanes.push(0); } lanes[k] = y.e; y.lane = k; });
    fg.forEach((y) => { y.of = 1 + Math.max(...fg.filter((z) => z.s < y.e && z.e > y.s).map((z) => z.lane)); });
    for (const y of items) {
      const x = y.x, tag = weekMode || x.bg ? 'div' : 'button';
      const e = h(tag, { class: 'ev' + (x.bg ? ' bg' : '') + (x.kind === 'block' ? ' block' : ''), type: tag === 'button' ? 'button' : null, onclick: tag === 'button' ? () => openItem(x) : null, 'aria-label': tag === 'button' ? `${x.title}, ${C.fmtTime(x.start)}` : null },
        h('b', { text: x.title }), !weekMode && !x.bg ? h('small', { text: C.fmtTime(x.start) }) : null);
      e.style.setProperty('--c', COLOR(x.color || (x.kind === 'fixed' ? 'deadlines' : x.cal)));
      /* never shorter than a 44 px tap: an item cut off by the end of the grid is drawn up from that end */
      const e0 = Math.min(y.e, H1 * 60), s0 = x.bg ? Math.max(y.s, H0 * 60) : Math.max(H0 * 60, Math.min(y.s, e0 - 46 / ppm));
      e.style.top = Math.max(0, top(s0)) + 'px'; e.style.height = Math.max(x.bg ? 4 : 22, top(e0) - top(s0) - 2) + 'px';
      if (x.kind === 'market') { e.style.left = 'auto'; e.style.right = '0'; e.style.width = '5px'; e.style.pointerEvents = 'none'; e.textContent = ''; e.setAttribute('title', x.title); }
      else if (x.bg) { e.style.left = '0'; e.style.right = '0'; e.style.pointerEvents = 'none'; }
      else if (n > 1 && y.of > 1) { const o = y.lane * 12; e.style.left = `${o + 2}px`; e.style.width = `calc(100% - ${o + 4}px)`; e.style.zIndex = String(2 + y.lane); e.style.boxShadow = y.lane ? '-2px 0 0 var(--surface)' : ''; }
      else { const w = 100 / y.of; e.style.left = `calc(${y.lane * w}% + 2px)`; e.style.width = `calc(${w}% - 4px)`; }
      if (x.done || x.missed) e.classList.add('dim');
      col.appendChild(e);
    }
    if (d === T.day && T.min >= H0 * 60 && T.min <= H1 * 60) { const nl = h('div', { class: 'nowl' }); nl.style.top = top(T.min) + 'px'; col.appendChild(nl); }
    grid.appendChild(col);
  });
  /* the week: the card runs edge to edge with a narrow hour column, so each day stays a 44 px tap at 375 px */
  const card = h('section', { class: 'card flat' + (weekMode ? ' wk7' : ''), style: weekMode ? '--hc:26px' : 'padding:6px 8px 8px' }, head, anyAll ? ad : null, grid);
  root.appendChild(card);
  if (weekMode) root.appendChild(h('p', { class: 'hint', text: 'Tap a day to open it and add events.' }));
}
function agendaRows(day, T) {
  const it = itemsFor(day), out = [];
  for (const x of it.allDay) out.push({ x, tm: 'all day' });
  for (const x of it.timed) out.push({ x, tm: C.fmtTime(x.start) });
  return out.map(({ x, tm }) => {
    const b = h('button', { type: 'button', class: 'ag', onclick: () => openItem(x) }, h('span', { class: 'tm', text: tm }), h('span', {}, h('b', { text: x.title }), x.sub ? h('small', { text: x.sub }) : null));
    b.style.setProperty('--c', COLOR(x.color || (x.kind === 'fixed' ? 'deadlines' : x.cal))); if (x.done || (x.missed)) b.classList.add('dim'); return b;
  });
}
function monthView(root, T) {
  const [y, m] = cur.split('-').map(Number), first = `${y}-${String(m).padStart(2, '0')}-01`, start = C.weekStart(first);
  if (!mSel || mSel.slice(0, 7) !== cur.slice(0, 7)) mSel = cur;
  const g = h('div', { class: 'month', role: 'grid', 'aria-label': C.MONL[m - 1] + ' ' + y });
  ['M', 'T', 'W', 'T', 'F', 'S', 'S'].forEach((w) => g.appendChild(h('span', { class: 'wd', 'aria-hidden': 'true', text: w })));
  for (let k = 0; k < 42; k++) {
    const d = C.addDays(start, k); if (k === 35 && d.slice(0, 7) !== cur.slice(0, 7)) break;
    const it = itemsFor(d), dots = [...it.allDay, ...it.timed.filter((x) => !x.bg)].slice(0, 4);
    const b = h('button', { type: 'button', class: (d.slice(0, 7) !== cur.slice(0, 7) ? 'out ' : '') + (d === T.day ? 'today' : ''), 'aria-pressed': String(d === mSel), 'aria-label': `${C.dayLong(d)}, ${it.allDay.length + it.timed.filter((x) => !x.bg).length} items`, onclick: () => { mSel = d; cur = d; A.render(); } },
      h('span', { text: String(Number(d.slice(8))) }), h('span', { class: 'dots' }, dots.map((x) => { const i = h('i'); i.style.setProperty('--c', COLOR(x.color || x.cal)); return i; })));
    g.appendChild(b);
  }
  root.appendChild(h('section', { class: 'card flat', style: 'padding:8px' }, g));
  const rows = agendaRows(mSel, T);
  root.appendChild(h('section', { class: 'card agenda' }, h('div', { class: 'sec-h' }, h('h2', { text: C.dayLong(mSel) }), btn('+ Event', () => openEvent(null, { day: mSel }), 'ghost')),
    rows.length ? rows : h('p', { class: 'empty', text: 'Nothing on this day.' })));
}
function agendaView(root, T) {
  const box = h('section', { class: 'card agenda' }); let n = 0;
  for (let k = 0; k < 30; k++) { const d = C.addDays(cur, k), rows = agendaRows(d, T).filter((r) => !/NQ cash session/.test(r.textContent)); if (!rows.length) continue; n++; box.appendChild(h('h3', { text: C.dayWord(d, T.day) === C.dayShort(d) ? C.dayLong(d) : `${C.dayWord(d, T.day)} · ${C.dayLong(d)}` })); rows.forEach((r) => box.appendChild(r)); }
  if (!n) box.appendChild(h('p', { class: 'empty', text: 'Nothing in the next 30 days. Add an event with + Event, or type one in quick add with a date and time.' }));
  root.appendChild(box);
}
export function renderCal(root, o) {
  const T = now(), P = A.st.prefs; if (!cur || (cur === curOf && T.day !== curOf)) cur = mSel = T.day; curOf = T.day;   // it stood on today and midnight passed: today again
  const v = P.calView;
  const acts = h('div', { class: 'row nowrap' }, btn('Plan my day', () => { const d = cur >= T.day ? cur : T.day; if (!(A.part && A.part('auto/' + d))) openPlan(d <= C.addDays(T.day, 1) ? d : T.day); }, 'ghost'), btn('+ Event', () => openEvent(null, { day: cur }), o && o.bare ? 'pri' : 'soft'));
  root.appendChild(o && o.bare ? h('div', { class: 'wd-acts end' }, acts) : h('div', { class: 'sec-h' }, h('h2', { class: 'view-t', text: 'Calendar' }), acts));
  root.appendChild(seg([['day', 'Day'], ['3day', '3 days'], ['week', 'Week'], ['month', 'Month'], ['agenda', 'Agenda']], v, (x) => { P.calView = x; save(); A.render(); }, 'Calendar view'));
  const step = v === 'day' ? 1 : v === '3day' ? 3 : v === 'week' ? 7 : v === 'agenda' ? 30 : 0;
  const move = (k) => { cur = step ? C.addDays(cur, k * step) : C.addMonths(cur.slice(0, 8) + '01', k); A.render(); };
  const days = v === 'day' ? [cur] : v === '3day' ? [cur, C.addDays(cur, 1), C.addDays(cur, 2)] : v === 'week' ? [0, 1, 2, 3, 4, 5, 6].map((k) => C.addDays(C.weekStart(cur), k)) : [];
  const [yy, mm] = cur.split('-').map(Number);
  const label = v === 'month' ? `${C.MONL[mm - 1]} ${yy}` : v === 'day' ? `${C.WDL[C.dow(cur)]}, ${C.MON[mm - 1]} ${Number(cur.slice(8))}` : v === 'agenda' ? `From ${C.dayShort(cur)}` : `${C.dayShort(days[0])} – ${C.dayShort(days[days.length - 1])}`;
  root.appendChild(h('div', { class: 'cal-nav' }, iconBtn('left', 'Earlier', () => move(-1)), h('span', { class: 'lbl', 'aria-live': 'polite', text: label }), iconBtn('right', 'Later', () => move(1)), btn('Today', () => { cur = T.day; mSel = T.day; A.render(); }, 'ghost')));
  const pills = h('div', { class: 'pills', role: 'group', 'aria-label': 'Calendars shown' });
  for (const c of C.CALS) { const on = !off(c.id), sw = h('span', { class: 'sw' }); sw.style.background = COLOR(c.id); pills.appendChild(h('button', { type: 'button', 'aria-pressed': String(on), onclick: () => { P.calsOff = on ? [...P.calsOff, c.id] : P.calsOff.filter((x) => x !== c.id); save(); A.render(); } }, sw, c.label)); }
  root.appendChild(h('details', { class: 'sub' }, h('summary', {}, 'Calendars', h('span', { class: 'n', text: `${C.CALS.length - P.calsOff.length} of ${C.CALS.length} shown` })), pills));
  if (v === 'month') monthView(root, T); else if (v === 'agenda') agendaView(root, T); else gridView(root, days, T, v === 'week');
  if (v === 'day' && cur === T.day) { const miss = C.missedBlocks(A.tasks, T.day, T.min); if (miss.length) root.appendChild(h('div', { class: 'gentle' }, h('span', { text: `${miss.length} planned block${miss.length === 1 ? '' : 's'} missed.` }), btn('Re-plan', () => (A.part && A.part('auto/' + T.day)) || openReplan(), 'soft'))); }
  const cf = days.flatMap((d) => C.afterConflicts(A.st.events, d)); if (cf.length) root.appendChild(h('p', { class: 'chip warn', text: cf[0].text }));
  const E = econInfo(), covers = E.to && (days[days.length - 1] || cur) > E.to;
  root.appendChild(h('p', { class: 'src', text: `${E.text}${covers ? ' Days after that show no news yet.' : ''} Trading: the NQ cash session (the thin strip on the right in the grid). Deadlines: your tasks, projects and goals, and the MFFU 7-day rule from the live PC report. Your own events are saved on this phone.` }));
}
export const calCursor = (d) => { cur = d; mSel = d; };
export { icon };
