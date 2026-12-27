/* REMINDERS (wave 12-26, p-remind). What an iPhone really allows: a web app cannot wake itself at a set time without a push server, a calendar can.
 * So the alarms go to the phone's own Calendar as one file (remind-core.js), and while the planner is open it rings by itself: a card on Today and,
 * if he allows it, a notification. Also here: today as a lock screen picture, and one locked file to move to the computer and back (remind-safe.js).
 * Nothing leaves this phone. Reading his plan never writes it; only "Remind me" and "Done" change it, both with the planner's own Undo. */
import * as K from './remind-core.js?v=1';
import { compare, readBackup } from './plxcore.js?v=1';

let C, ui, A, box, h, last = 0, watching = null, pageApi = null, shown = '', all = false;
const slots = new Set(), open = new Set();
const touch = () => matchMedia('(pointer: coarse)').matches, apple = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1);
const homeApp = () => navigator.standalone === true || matchMedia('(display-mode: standalone)').matches, here = () => (touch() ? 'phone' : 'computer');
if (!document.querySelector('link[data-remind]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./remind.css?v=1', import.meta.url).href; l.dataset.remind = ''; document.head.appendChild(l); }

function use(api) { ({ C, ui } = api); A = ui.A; h = ui.h; box = box || api.store('remind', {}); }
const prefs = () => K.norm(box.get(), C);
const put = (patch) => box.set((old) => { const P = K.norm(old, C); return { ...P, ...(typeof patch === 'function' ? patch(P) : patch) }; });
/** one reading of the plan: his settings, everything that can ring, the single rings of the next days */
function read(days) { const P = prefs(), now = ui.now(), list = K.entries(A.st, A.tasks, P, C, now.day); return { P, now, list, rings: K.coming(list, P, C, ui.localEpoch, now.day, days == null ? 7 : days) }; }
/** the rings since yesterday, for the card and the notices: a late alarm or a snooze does not end at midnight */
function recent(P, now) { const y = C.addDays(now.day, -1); return K.coming(K.entries(A.st, A.tasks, P, C, y), P, C, ui.localEpoch, y, 2); }
const timeOf = (r) => (r.e.start ? C.fmtTime(r.e.start) : C.fmtTime(prefs().dueAt));
const clockOf = (ms) => C.fmtTime(C.toHm(C.nowOf(new Date(ms)).min));

/* ------------------------------------------------------------------ files */
/** the phone's share sheet, a download elsewhere; false = he closed it */
async function give(data, name, type) {
  const f = new File([data], name, { type });
  if (touch() && navigator.canShare && navigator.canShare({ files: [f] })) { try { await navigator.share({ files: [f] }); return true; } catch (e) { if (e && e.name === 'AbortError') return false; if (e && e.name === 'NotAllowedError') return again(f); } }
  const a = h('a', { href: URL.createObjectURL(f), download: name }); document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000); return true;
}
/** locking took longer than a tap counts for on a phone: the file is ready, a fresh tap sends it */
const again = (f) => new Promise((ok) => { let sent = false; ui.sheet('Your file is ready', (b) => b.append(h('div', { class: 'rm-sheet' }, h('p', { text: f.name }), h('div', { class: 'wc-btns' }, ui.wcBtn('Save or send it', async () => { if (sent) return; sent = true; let r = true; try { await navigator.share({ files: [f] }); } catch (e) { r = false; } ui.closeAll(); ok(r); })))));
  const d = document.getElementById('sheet'); if (d) d.addEventListener('close', () => { if (!sent) ok(false); }, { once: true }); });
async function toCalendar(list) {
  const { P, now } = read(0), f = K.makeIcs(list, P, C, now, ui.localEpoch);
  if (!f.n) { ui.toast('Nothing left to ring there.'); return; }
  if (!(await give(f.text, `planner-alarms-${now.day}.ics`, 'text/calendar'))) return;
  put({ sent: f.sent, old: f.old }); redraw();
  ui.toast(`${K.countWord(f.n, 'alarm')} in the file. Now add ${f.n === 1 ? 'it' : 'them'} to Calendar.`, () => { put({ sent: P.sent, old: P.old }); redraw(); ui.toast('They count as not added.'); }, 'It did not work');
}

/* ------------------------------------------------------------------ while the planner is open */
const perm = () => ('Notification' in window ? Notification.permission : 'none');
async function notify(title, body, tag) {
  if (perm() !== 'granted') return false;
  const o = { body, tag: 'plan-' + tag, icon: new URL('../../jarvis/icon-192.png', import.meta.url).href, data: { page: 'renaissance/planner.html?stay=1#daily' } };
  try { const reg = navigator.serviceWorker && (await navigator.serviceWorker.getRegistration()); if (reg && reg.active) { await reg.showNotification(title, o); return true; } } catch (e) { /* the page itself tries */ }
  try { new Notification(title, o); return true; } catch (e) { return false; }   // a phone only takes them from the worker
}
/* the planner says these itself (planner.js reminders()): a banner, and on a computer a notification */
const planner = (r) => (r.e.kind === 'event' && r.e.src.remind > 0 && r.e.lead === r.e.src.remind) || (r.e.kind === 'task' && r.e.lead === 0);
function badge(P) { if (!P.badge || !navigator.setAppBadge) return; const T = ui.now().day, n = A.tasks.filter((t) => C.isToday(t, T) || C.isOverdue(t, T)).length; if (shown === String(n)) return; shown = String(n); (n ? navigator.setAppBadge(n) : navigator.clearAppBadge()).catch(() => {}); }
function tick() {
  const { P, now } = read(0), rings = recent(P, now), from = Math.max(last, now.ms - 3e5); last = now.ms;
  for (const r of K.dueNow(rings, P, from, now.ms)) {
    const late = !!P.snooze[r.key], theirs = !late && planner(r), w = r.e.start ? timeOf(r) : 'Due today';
    if (!theirs) ui.toast(`${r.e.title} · ${w}`);
    if ((P.notify || (touch() && A.st.prefs.notify)) && !(theirs && A.st.prefs.notify && !touch())) notify(r.e.title, w, r.key);
  }
  badge(P); for (const a of slots) card(a);
}
function watch(api) {
  if (watching && !watching.aborted) return; watching = api.signal; last = ui.now().ms;
  api.every(15000, tick); api.bus.on('show', tick); api.bus.on('restored', () => { shown = ''; redraw(); tick(); });
}

/* ------------------------------------------------------------------ the card on Today: only when something needs him */
function card(api) {
  const { P, now, list } = read(0), rings = recent(P, now), due = K.ringing(rings, P, now.ms), r = due[0];
  const todo = !r && Object.keys(P.sent).length && P.later !== now.day ? K.diff(list, P, C, now, ui.localEpoch).todo.filter((e) => { const d = K.nextDay(e, now.day, C); return d && d <= C.addDays(now.day, 1) && ui.localEpoch(d, e.start || P.dueAt) > now.ms; }) : [];
  const sig = r ? `${r.key}|${due.length}|${r.e.title}|${K.inWords(r.startMs - now.ms)}` : todo.length ? 'todo' + todo.map((e) => e.uid + e.title).join() : ''; if (api.el.sig === sig && (api.el.firstChild || !sig)) return;
  const had = api.el.contains(document.activeElement); api.el.sig = sig; ui.clear(api.el); if (!sig) return;
  const top = (ic, t, s) => h('div', { class: 'rm-top' }, ui.ico(ic), h('div', { 'aria-live': 'polite' }, h('b', { text: t }), h('small', { text: s }))), drop = (patch) => { put(patch); card(api); };
  const seen = (P2) => ({ ...K.tidy(P2, now.ms), seen: { ...K.tidy(P2, now.ms).seen, [r.key]: now.ms }, snooze: Object.fromEntries(Object.entries(P2.snooze).filter(([k]) => k !== r.key)) });
  if (r) {
    const t = r.e.kind !== 'event' && r.e.id && A.tasks.find((x) => x.id === r.e.id), more = due.length - 1;
    api.el.append(h('section', { class: 'wc-panel rm-now', 'aria-label': 'Reminder' },
      top('clock', r.e.title, `${r.e.start ? `${timeOf(r)}, ${K.inWords(r.startMs - now.ms)}` : 'Due today'}${r.e.loc ? ' · ' + r.e.loc : ''}${more ? ` · ${more} more` : ''}`),
      h('div', { class: 'wc-btns' }, t ? ui.wcBtn('Done', () => { put(seen); ui.toggleDone(t.id); card(api); }) : null, ui.wcBtn('Snooze 10 min', () => drop((P2) => ({ snooze: { ...P2.snooze, [r.key]: ui.now().ms + 6e5 } })), 'soft'), ui.wcBtn('Hide', () => drop(seen), 'ghost'))));
  } else {
    api.el.append(h('section', { class: 'wc-panel rm-now', 'aria-label': 'Alarms' }, top('calplus', `${K.countWord(todo.length, 'alarm')} not in your Calendar yet`, todo.slice(0, 2).map((e) => e.title).join(', ') + (todo.length > 2 ? ` and ${todo.length - 2} more` : '')),
      h('div', { class: 'wc-btns' }, ui.wcBtn(todo.length === 1 ? 'Add it' : 'Add them', () => toCalendar(todo).then(() => card(api))), ui.wcBtn('Not today', () => drop({ later: now.day }), 'ghost'))));
  }
  if (had) { const b = api.el.querySelector('button'); if (b) b.focus({ preventScroll: true }); }
}

/* ------------------------------------------------------------------ the page */
let P1 = null;   // its live pieces: { alarms, rings, open }
function redraw() { if (!P1) return; const y = scrollY, a = document.activeElement, id = a && P1.root.contains(a) ? a.dataset.k : null; drawAlarms(); drawRings(); drawOpen(); if (id) { const b = P1.root.querySelector(`[data-k="${CSS.escape(id)}"]`); if (b) b.focus({ preventScroll: true }); } if (scrollY !== y) scrollTo({ top: y, behavior: 'instant' }); for (const s of slots) card(s); }
const sub = (key, label, body) => { const d = h('details', { class: 'rm-sub', open: open.has(key) }, h('summary', { 'data-k': 'sub-' + key }, label, ui.ico('chev-d')), body); d.addEventListener('toggle', () => { if (d.open) open.add(key); else open.delete(key); }); return d; };
const steps = (...t) => h('ol', { class: 'rm-steps' }, t.map((x) => h('li', {}, h('span', { text: x }))));

function drawAlarms() {
  const { P, now, list, rings } = read(7), live = rings.filter((r) => r.at && r.startMs > now.ms), next = live.slice().sort((a, b) => a.at - b.at).find((r) => r.at > now.ms) || live[0], d = K.diff(list, P, C, now, ui.localEpoch), root = ui.clear(P1.alarms);
  const p = ui.wcPanel({ icon: 'clock', title: 'Next alarm', cls: 'rm-first', side: live.length ? `${live.length} in 7 days` : null });
  if (next) {
    const [t, ap] = clockOf(Math.max(next.at, now.ms)).split(' '), day = C.dayOf(new Date(next.at));
    p.append(h('div', { class: 'rm-next' }, h('p', { class: 'rm-clock' }, t, h('small', { text: ap })), h('div', {}, h('b', { text: next.e.title }), h('span', { text: day === now.day ? K.inWords(next.at - now.ms) : C.dayWord(day, now.day) }), next.e.lead > 0 && next.at > now.ms ? h('span', { text: `starts ${timeOf(next)}` }) : next.e.start ? null : h('span', { text: 'due that day' }))));
  } else p.append(ui.wcEmpty(list.length ? 'Nothing rings in the next 7 days.' : 'Nothing to ring yet. Give a task a time, or type one under Remind me.'));
  if (d.todo.length) {
    const n = d.todo.length, first = !Object.keys(P.sent).length;
    p.append(ui.wcBtn(`Put ${first ? K.countWord(n, 'alarm') : K.countWord(n, d.fresh.length ? 'new alarm' : 'changed alarm')} in Calendar`, () => { const x = read(0); toCalendar(K.diff(x.list, x.P, C, x.now, ui.localEpoch).todo); }, 'rm-go', 'calplus', { 'data-k': 'go' }),
      h('p', { class: 'rm-note', text: first ? `The Calendar app rings them, also when Olympus is closed.` : `${K.countWord(d.same.length, 'alarm')} ${d.same.length === 1 ? 'is' : 'are'} there already.` }));
  } else if (d.same.length) p.append(h('p', { class: 'rm-state' }, ui.ico('checkcircle'), d.same.length === 1 ? 'Your alarm is in the calendar file you saved' : `All ${d.same.length} alarms are in the calendar file you saved`));
  if (list.some((e) => e.lead >= 0)) p.append(sub('how', touch() ? 'How to add them on an iPhone' : 'How to add them', h('div', {}, touch() ? steps('Tap the button, then Save to Files.', 'Open the Files app and tap the file.', 'Tap Add All and pick a calendar. A new one named Planner is easy to clear later.') : steps('Press the button: a calendar file is saved on this computer.', 'Open it with your calendar app, or send it to your phone and tap it there.', 'Pick a calendar of its own, named Planner: it is easy to clear later.'),
    h('p', { class: 'rm-p', text: `${apple() ? 'If Files only shows the text, mail the file to yourself and tap it in Mail. ' : ''}It rings like any calendar alert, so silent mode and Focus keep it quiet. Repeating ones run ${K.WEEKS} weeks, then you add them again here.` }),
    d.same.length ? h('div', { class: 'plx-btns' }, ui.wcBtn(`Make the file again with all ${list.filter((e) => e.lead >= 0).length}`, () => toCalendar(list), 'soft', null, { 'data-k': 'again' })) : null)));
  if (d.old.length) p.append(sub('old', `${K.countWord(d.old.length, 'old alarm')} to delete in Calendar`, h('div', {}, h('p', { class: 'rm-p', text: 'You moved, finished or removed these here. This app cannot reach into your Calendar, so they may still ring there.' }), h('ul', { class: 'rm-list' }, d.old.slice(0, 20).map((o) => h('li', { class: 'rm-set' }, h('span', {}, h('b', { text: o.t }), h('small', { text: o.w }))))),
    h('div', { class: 'plx-btns' }, ui.wcBtn('I deleted them', () => { const was = P; put((x) => ({ old: [], sent: Object.fromEntries(Object.entries(x.sent).filter(([k]) => !d.old.some((o) => o.uid === k))) })); redraw(); ui.toast('List cleared', () => { put({ old: was.old, sent: was.sent }); redraw(); }); }, 'soft', null, { 'data-k': 'gone' })))));
  root.appendChild(p);
  const show = rings.filter((r) => r.startMs > now.ms), cut = all ? show : show.slice(0, 6);
  if (show.length) {
    const L = ui.wcPanel({ icon: 'calendar', cls: 'rm-week', title: 'The next 7 days', side: 'Tap to edit' }); let day = '', ul = null;
    for (const r of cut) {
      if (r.day !== day) { day = r.day; ul = h('ul', { class: 'rm-list' }); L.append(h('p', { class: 'rm-day', text: C.dayWord(day, now.day) }), ul); }
      const s = r.e.lead < 0 ? 'No alarm' : r.e.start ? (r.e.lead ? `Rings ${r.e.lead >= 1440 ? '1 day before' : clockOf(r.at)}` : 'Rings at the time') : `Rings ${clockOf(r.at)}${r.e.lead >= 1440 ? ' the day before' : ''}`;
      ul.append(h('li', {}, h('button', { type: 'button', class: 'rm-row' + (r.e.lead < 0 ? ' quiet' : ''), 'data-k': r.key, onclick: () => rowSheet(r) }, h('time', { text: r.e.start ? timeOf(r) : 'Due' }), h('span', {}, h('b', { text: r.e.title }), h('small', { text: s + (r.e.rule ? ', repeats' : '') })), ui.ico('chev-r'))));
    }
    if (show.length > 6) L.append(ui.wcMore(all ? 'Show fewer' : `All ${show.length}`, () => { all = !all; redraw(); }));
    root.appendChild(L);
  }
}
function rowSheet(r) {
  const e = r.e; pageApi.sheet({ title: 'Alarm', build: (b, close) => {
    const pick = h('div', { class: 'rm-pick', role: 'group', 'aria-label': 'When it rings' }, (e.start ? K.LEADS : [[0, 'That day'], [1440, 'The day before'], [-1, 'No alarm']]).map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(e.lead === v), onclick: () => { put((P) => ({ own: { ...P.own, [e.uid]: v } })); close(); redraw(); } }, l)));
    const t = A.tasks.find((x) => x.id === e.id);
    b.append(h('div', { class: 'rm-sheet' }, h('p', { class: 'lead', text: `${e.title} · ${C.dayWord(r.day, ui.now().day)}${e.start ? ', ' + timeOf(r) : ''}` }), pick, h('div', { class: 'wc-btns' }, e.lead >= 0 ? ui.wcBtn('Put only this one in Calendar', () => { close(); toCalendar([e]); }, 'soft') : null, t && e.kind !== 'event' ? ui.wcBtn('Open the task', () => { close(); ui.openTask(t.id); }, 'ghost') : null)));
  } });
}

/* ---- Remind me */
function remindMe() {
  const inp = h('input', { type: 'text', 'aria-label': 'What should I remind you of?', placeholder: 'Call the bank 3pm', maxlength: '200', autocomplete: 'off', enterkeyhint: 'done', 'data-k': 'rm-in' }), got = h('p', { class: 'rm-got', 'aria-live': 'polite' }), chips = h('div', { class: 'rm-chips' });
  const parse = () => { const n = ui.now(); return C.parseQuick(inp.value, n.day, n.min, { status: 'inbox' }); };
  const say = () => { const v = inp.value.trim(), p = v && parse(); got.textContent = !v ? 'Type it, then pick when.' : p.due && p.time ? `${p.text}: ${C.describe(p, ui.now().day).filter((x) => x[0] !== '#').join(', ')}. Press Set.` : p.due ? `${p.text}: ${C.dayWord(p.due, ui.now().day)}. Add a time, or pick one.` : 'Now pick when.'; };
  const add = (day, hm) => {
    const v = inp.value.trim(); if (!v) { got.textContent = 'What should I remind you of?'; inp.focus(); return; }
    const n = ui.now(), p = parse(); if (day) { p.due = day; p.time = hm; p.status = ''; } if (!p.time) { say(); inp.focus(); return; }
    const t = C.makeTask(p, n.ms); if (!t) return; A.tasks.push(t); inp.value = ''; say();
    ui.commit(`Reminder set: ${C.dayWord(t.due, n.day)}, ${C.fmtTime(t.time)}`, () => { A.tasks = A.tasks.filter((x) => x.id !== t.id); ui.commit('Removed'); redraw(); }); inp.blur(); redraw();
  };
  inp.addEventListener('input', say);
  const paint = () => ui.clear(chips).append(...K.quick(ui.now(), C).map(([l, d, t]) => ui.wcBtn(l, () => add(d, t), 'soft'))); paint(); say();
  const p = ui.wcPanel({ icon: 'pen', title: 'Remind me', cls: 'rm-ask' });
  p.append(h('form', { class: 'rm-in', autocomplete: 'off', onsubmit: (e) => { e.preventDefault(); add(); } }, inp, h('button', { type: 'submit', class: 'wc-btn soft', text: 'Set' })), got, chips); p.paint = paint; p.field = inp; return p;
}

/* ---- the folded parts */
function fold(key, ic, title, line, body) {
  const s = h('span', { text: line }), d = h('details', { class: 'wc-fold', id: 'rm-' + key, open: open.has(key) }, h('summary', { 'data-k': 'f-' + key }, ui.ico(ic), h('span', { class: 'ft' }, h('b', { text: title }), s), (() => { const c = ui.ico('chev-d'); c.classList.add('chev'); return c; })()), h('div', { class: 'wc-fold-b' }, body));
  d.addEventListener('toggle', () => { if (d.open) open.add(key); else open.delete(key); }); d.line = s; return d;
}
const sw = (on, label, k, fn) => h('button', { type: 'button', class: 'plx-sw', role: 'switch', 'aria-checked': String(on), 'aria-label': label, 'data-k': k, onclick: () => fn(!on) }, h('i'));
function drawRings() {
  const { P } = read(0), T = K.times(A.st, P, C), set = (patch) => { put(patch); redraw(); }, root = ui.clear(P1.rings);
  const time = (k, v, label) => h('input', { type: 'time', value: v, 'aria-label': label, 'data-k': 't-' + k, onchange: (e) => { if (C.hmOk(e.target.value)) set({ [k]: e.target.value }); } });
  const row = (k, name, line, extra) => h('div', { class: 'rm-set' }, h('span', {}, h('b', { text: name }), h('small', { text: line }), P[k] ? extra : null), sw(P[k], name, 's-' + k, (v) => set({ [k]: v })));
  root.append(row('events', 'Events', P.events ? 'Unless the event says else' : 'Quiet', ui.select(K.LEADS.filter((x) => x[0] >= 0).map(([v, l]) => [v, l.replace(' hours', ' h').replace('1 hour', '1 h').replace('At the time', 'On time')]), P.lead, (v) => set({ lead: Number(v) }), { 'aria-label': 'Events ring', 'data-k': 'lead' })),
    row('tasks', 'Tasks with a time', 'At their time'), row('due', 'Due days', 'Goal deadlines too', time('dueAt', P.dueAt, 'Due days ring at')), row('blocks', 'Planned blocks', 'When a block starts'),
    row('morning', 'Plan the day', 'Every morning', time('morningAt', T.morning, 'Plan the day at')), row('evening', 'Close the day', 'Every evening', time('eveningAt', T.evening, 'Close the day at')));
  const on = ['events', 'tasks', 'due', 'blocks', 'morning', 'evening'].filter((k) => P[k]).length; if (P1.fRings) P1.fRings.line.textContent = `${on} of 6 kinds on`;
}
function drawOpen() {
  const P = prefs(), pm = perm(), root = ui.clear(P1.open), p = (t) => h('p', { class: 'rm-p', text: t }), set = (x) => { put(x); redraw(); };
  root.append(p(`While Olympus is open it shows a card on Today at the right minute. ${touch() ? 'A phone puts a web app to sleep seconds after you leave it, so for a closed app use Calendar.' : 'A closed window cannot ring: for that, use Calendar.'}`));
  if (pm === 'none' || (apple() && !homeApp())) root.append(p(apple() ? 'Notifications need the home screen app: in Safari tap Share, Add to Home Screen, then open Olympus from its icon.' : 'This browser has no notifications.'));
  else if (pm === 'denied') root.append(p(apple() ? 'Notifications are off for Olympus. Turn them on in the iPhone\'s Settings, Notifications, Olympus.' : 'Notifications are blocked for this site. Allow them in the browser\'s site settings.'));
  else if (pm === 'default') root.append(h('div', { class: 'wc-btns' }, ui.wcBtn('Allow notifications', async () => { let r = 'default'; try { r = await Notification.requestPermission(); } catch (e) { /* not here */ } set({ notify: r === 'granted' }); ui.toast(r === 'granted' ? 'On while Olympus is open' : 'Not allowed. Nothing changed.'); }, 'soft', null, { 'data-k': 'allow' })));
  else {
    root.append(h('div', { class: 'rm-set' }, h('span', {}, h('b', { text: 'Notification at the minute' }), h('small', { text: 'While Olympus is open' })), touch() && A.st.prefs.notify ? h('small', { text: 'On in Settings' }) : sw(P.notify, 'Notification at the minute', 'notify', (v) => set({ notify: v }))));
    if (navigator.setAppBadge) root.append(h('div', { class: 'rm-set' }, h('span', {}, h('b', { text: 'Number on the app icon' }), h('small', { text: 'Tasks left today, as of the last time you looked' })), sw(P.badge, 'Number on the app icon', 'badge', (v) => { set({ badge: v }); shown = ''; if (v) badge(prefs()); else navigator.clearAppBadge().catch(() => {}); })));
    root.append(h('div', { class: 'wc-btns' }, ui.wcBtn('Send a test', async () => { const ok = await notify('Test from your planner', 'This is how a reminder looks.', 'test'); ui.toast(ok ? 'Sent. Nothing there? Focus or silent mode may hide it.' : 'This device did not take it.'); }, 'soft', null, { 'data-k': 'test' })));
  }
  if (P1.fOpen) P1.fOpen.line.textContent = pm === 'granted' && (P.notify || (touch() && A.st.prefs.notify)) ? 'Card on Today and a notification' : 'Card on Today';
}
function lookPart() {
  const p = (b, t) => h('p', { class: 'rm-p' }, b ? h('b', { text: b + ' ' }) : null, t), day = () => { const n = ui.now(); return K.dayCard(A.st, A.tasks, C, n.day, n.min, 8); };
  return [p('Widget.', touch() ? 'Hold the lock or home screen, add the Calendar widget. It shows everything you put in Calendar and stays fresh by itself.' : 'On the phone: add its Calendar widget. It shows everything you put in Calendar and stays fresh by itself.'), p('Picture.', 'Today as a wallpaper. It is a photo: make a new one each morning.'),
    h('div', { class: 'wc-btns' }, ui.wcBtn('Make today\'s picture', () => picture(day()), 'soft', null, { 'data-k': 'pic' }), ui.wcBtn('Copy today as text', async () => { try { await navigator.clipboard.writeText(K.cardText(day())); ui.toast('Copied'); } catch (e) { ui.toast('This device did not allow copying.'); } }, 'soft')),
    apple() ? h('p', { class: 'rm-p', text: 'An icon made in the Shortcuts app opens Safari, and Safari keeps a separate, empty planner. Always use the Olympus icon.' }) : null].filter(Boolean);
}
async function picture(d) {
  let M, b; try { M = await import('./remind-card.js?v=1'); b = await M.blob(M.draw(d)); } catch (e) { ui.toast('The picture could not be made.'); return; }
  const url = URL.createObjectURL(b); setTimeout(() => URL.revokeObjectURL(url), 6e5);
  pageApi.sheet({ title: 'Today on your lock screen', build: (el) => el.append(h('div', { class: 'rm-sheet' }, h('img', { src: url, alt: `${d.title}: ${d.rows.map((r) => r.text).join(', ')}`, width: M.W, height: M.H }), h('div', { class: 'wc-btns' }, ui.wcBtn('Save the picture', async () => { if (await give(b, `today-${ui.now().day}.png`, 'image/png')) ui.toast('Saved'); })), h('p', { text: `${touch() ? 'Save Image, then Photos, Share, Use as Wallpaper. ' : ''}Anyone who sees your lock screen can read it.` }))) });
}

/* ---- one locked file: phone to computer and back */
const safe = () => import('./remind-safe.js?v=1');
function movePart() {
  const inp = h('input', { type: 'text', 'aria-label': 'Passphrase', placeholder: 'At least 10 letters', autocomplete: 'off', autocapitalize: 'none', autocorrect: 'off', spellcheck: 'false', maxlength: '200', 'data-k': 'pass' }), msg = h('p', { class: 'rm-msg', 'aria-live': 'polite' }), file = h('input', { type: 'file', accept: 'application/json,.json', class: 'vh', tabindex: '-1', 'aria-label': 'Pick a planner file' });
  if (!(globalThis.crypto && crypto.subtle)) return [h('p', { class: 'rm-p', text: 'Locking a file needs the https address of Olympus. Open it there, or use the plain backup on Planner parts.' })];
  const mk = ui.wcBtn('Save the locked file', async () => {
    const S = await safe(); if (S.clean(inp.value).length < S.MIN) { msg.textContent = 'Use at least 10 letters, or let me make one.'; inp.focus(); return; }
    mk.disabled = true; msg.textContent = 'Locking…'; let text; try { text = await S.lock(window.OlyPlx.backup(), inp.value, ui.now().ms); } catch (e) { msg.textContent = 'This device could not lock the file. Nothing was saved.'; mk.disabled = false; return; }
    mk.disabled = false; const ok = await give(text, `olympus-planner-locked-${ui.now().day}.json`, 'application/json'); msg.textContent = ok ? 'Locked file saved. Keep the passphrase: nobody can open the file without it.' : 'Not saved.';
  }, '', null, { 'data-k': 'lock' });
  file.addEventListener('change', async () => { const f = file.files && file.files[0]; file.value = ''; if (!f) return; const S = await safe(), r = S.look(f.size > 12e6 ? null : await f.text()); if (!r.ok) { msg.textContent = r.why + ' Nothing was changed.'; return; } msg.textContent = ''; if (!r.locked) { ask(r.x, msg); return; } unlock(S, r.x, msg); });
  return [h('p', { class: 'rm-p', text: `Your plan and every part of it in one file, locked on this ${here()}. Send it by AirDrop, mail or a stick: without the passphrase it is noise.` }),
    h('label', { class: 'rm-l' }, 'Passphrase', inp), h('div', { class: 'wc-btns' }, ui.wcBtn('Make one for me', async () => { const w = (await safe()).phrase(6); inp.value = w; msg.textContent = 'Write it down, or keep it in your password app. It is not stored here.'; }, 'soft', null, { 'data-k': 'phrase' }), mk), msg,
    h('p', { class: 'rm-p' }, h('b', { text: 'On the other device: ' }), 'open this same page there and tap Open a file.'), h('div', { class: 'wc-btns' }, ui.wcBtn('Open a file', () => file.click(), 'soft', null, { 'data-k': 'openf' })), file];
}
function unlock(S, x, msg) {
  pageApi.sheet({ title: 'Open the locked file', build: (b, close) => {
    const inp = h('input', { type: 'text', 'aria-label': 'Passphrase', placeholder: 'The passphrase', autocomplete: 'off', autocapitalize: 'none', autocorrect: 'off', spellcheck: 'false', maxlength: '200' }), bad = h('p', { class: 'rm-bad', role: 'alert' }), go = h('button', { type: 'submit', class: 'wc-btn', text: 'Open' });
    b.append(h('form', { class: 'rm-sheet', autocomplete: 'off', onsubmit: async (e) => {
      e.preventDefault(); if (go.disabled || !S.clean(inp.value)) return; go.disabled = true; go.textContent = 'Opening…'; bad.textContent = ''; const r = await S.open(x, inp.value); go.disabled = false; go.textContent = 'Open';
      if (!r.ok) { bad.textContent = r.why; inp.focus(); return; } if (!b.isConnected) return; inp.value = ''; close(); ask(r.obj, msg);
    } }, h('p', { text: `${x.saved > 0 ? `Saved ${C.dayLong(C.dayOf(new Date(x.saved)))}. ` : ''}Capitals and dashes do not matter. You see what would change before anything does.` }), inp, bad, h('div', { class: 'wc-btns' }, go)));
    setTimeout(() => inp.focus(), 50);
  } });
}
/** the file with its keys in the order that never needs more room than the end does (what gets shorter first), or null when it does not fit: a restore that stops half way would leave a mixed plan */
function fitting(x) {
  if (!x || typeof x.keys !== 'object' || !x.keys) return x; const size = (k) => { const v = localStorage.getItem(k); return (typeof x.keys[k] === 'string' ? x.keys[k].length : 0) - (v == null ? -k.length : v.length); }, ks = Object.keys(x.keys).sort((a, b) => size(a) - size(b)), more = ks.reduce((n, k) => n + size(k), 0), T = 'olympus.plx.room';
  try { if (more > 0) localStorage.setItem(T, ' '.repeat(more)); } catch (e) { return null; } finally { localStorage.removeItem(T); } return { ...x, keys: Object.fromEntries(ks.map((k) => [k, x.keys[k]])) };
}
/** the host's own question before anything is replaced (host.js askRestore, once it is on OlyPlx); until then the same words here */
function ask(x, msg) {
  const say = (t) => { msg.textContent = t ? t + ' Nothing was changed.' : ''; }; x = fitting(x); if (!x) { say(`There is not enough room on this ${here()} for that file.`); return; } if (typeof window.OlyPlx.ask === 'function') { say(window.OlyPlx.ask(x)); return; }
  const r = readBackup(x); if (!r.ok) { say(r.why); return; } const d = compare(r.keys, window.OlyPlx.backup().keys), n = (L) => K.countWord(L, 'task'), go = (missing) => { ui.closeAll(); const q = window.OlyPlx.restore(x, missing); if (!q.ok) ui.toast(q.why); };
  const names = (L, w) => (L.length ? h('details', { class: 'plx-names' }, h('summary', { text: `${n(L.length)} ${w}` }), h('ul', {}, L.slice(0, 40).map((t) => h('li', { text: t.text })), L.length > 40 ? h('li', { text: `and ${L.length - 40} more` }) : null)) : null);
  pageApi.sheet({ title: 'Bring this here?', build: (b) => b.append(...[h('p', { class: 'lead', text: `${r.exported ? `Saved ${C.dayLong(C.dayOf(new Date(r.exported)))}` : 'A backup'}: ${r.tasks == null ? 'no task list' : n(r.tasks)}${r.parts ? ` and what ${K.countWord(r.parts, 'part')} saved` : ''}.` }), names(d.back, 'would be added'), names(d.leave, `on this ${here()} would go`), d.changed ? h('p', { class: 'wc-meta', text: `${n(d.changed)} would change to how ${d.changed === 1 ? 'it is' : 'they are'} in the file.` }) : null,
    !d.back.length && !d.leave.length && !d.changed ? h('p', { class: 'wc-meta', text: 'Your tasks are the same as here.' }) : null, h('div', { class: 'plx-btns' }, d.back.length ? ui.wcBtn('Only add the missing tasks', () => go(true)) : null, ui.wcBtn('Replace everything', () => go(false), d.back.length ? 'soft' : ''), ui.wcBtn('Leave it', () => ui.closeAll(), 'ghost')), h('p', { class: 'wc-meta', text: 'Undo works right after.' })].filter(Boolean)) });
}

export default {
  id: 'remind', title: 'Reminders', line: 'Alarms, lock screen, move to another device', slots: ['today-top'], order: 90, fold: false,

  mount(el, api) { use(api); slots.add(api); api.signal.addEventListener('abort', () => slots.delete(api), { once: true }); watch(api); card(api); badge(prefs()); },
  update(api) { use(api); watch(api); card(api); badge(prefs()); },
  glance(api) { use(api); const { now, rings } = read(1), r = rings.find((x) => x.at && x.startMs > now.ms); return r ? `${r.day === now.day ? '' : 'Tomorrow '}${timeOf(r)} next` : 'Nothing rings today'; },

  page(el, api) {
    use(api); pageApi = api; watch(api); open.clear(); all = false; const want = api.path.split('/')[0]; if (want === 'move') open.add('move'); if (want === 'picture') open.add('look');
    const alarms = h('div'), rings = h('div'), opn = h('div', { class: 'wc-stack' }), form = remindMe(), root = h('div', { class: 'plx-remind' }, alarms, h('div', {}, form)); P1 = { root, alarms, rings, open: opn };
    P1.fRings = fold('rings', 'sliders', 'What rings', '', rings); P1.fOpen = fold('open', 'phone', 'With the app open', '', opn);
    root.lastChild.append(P1.fRings, P1.fOpen, fold('look', 'grid', 'On your lock screen', 'Widget, or today as a picture', lookPart()), fold('move', 'laptop', touch() ? 'Move to the computer' : 'Move to the phone', 'One locked file, both ways', movePart()));
    el.append(root); redraw(); const mine = P1; api.signal.addEventListener('abort', () => { if (P1 === mine) P1 = null; }, { once: true });
    api.bus.on('minute', () => { form.paint(); if (!document.querySelector('dialog[open]') && !/^(INPUT|SELECT)$/.test((document.activeElement || {}).tagName || '')) redraw(); }); api.bus.on('show', redraw);
    /* the planner's own Undo (its round button, its note) does not call a part's page: look whether the plan was saved since */
    let at = A.st.updated; api.every(400, () => { if (A.st.updated === at || document.querySelector('dialog[open]')) return; at = A.st.updated; redraw(); });
    if (want === 'add') form.field.focus(); if (want === 'move' || want === 'picture') requestAnimationFrame(() => { const d = document.getElementById(want === 'move' ? 'rm-move' : 'rm-look'); if (d) d.scrollIntoView({ block: 'start', behavior: 'instant' }); });
  },
};
