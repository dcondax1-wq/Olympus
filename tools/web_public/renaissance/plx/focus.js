/* FOCUS (w26 p-focus), a planner module (docs/WAVE_1226.md, part P). In a slot: one line ("Start 25 min on ..." or the running clock), or
 * nothing. Everything else is planner.html#x/focus: pick a task, 25 / 50 / 90 minutes, then a full screen with the living ring.
 * ONE timer (A.st.timer) and ONE history (A.st.focus), in plancore's shapes and saved through planui's save(): Analytics, Reviews and the
 * export count these sessions like any other. The clock is worked out from the time of day, never counted, so a locked phone, a closed tab
 * and a reload are all right; a session that ended while he was away is recorded once. Pure part: focus-core.js. */
import * as K from './focus-core.js?v=1';

const DEF = { ask: '', sound: '', vol: .5, chime: false, wake: true };
const PICK = 'plx.focus.pick';   // sessionStorage: "Focus on it" from a task (planlife.focusTask) leaves the task id here
let api = null, st0 = null, A = null, C = null, h = null, ui = null;
const slots = new Set(); let page = null, tick = 0, dlg = null, ring = null, snd = null, wl = null, quietAt = 0, title0 = '', lastMin = -1;
let pick = null, aim = '', back = null, brkOver = false, wentAway = false, leaving = false;

/* ------------------------------------------------------------------ small helpers */
const T = () => ui.now();
const opts = () => ({ ...DEF, ...(st0.get() || {}) });
const setOpt = (o) => st0.set({ ...opts(), ...o });
const task = (id) => (id ? A.tasks.find((t) => t.id === id) : null) || null;
const tmr = () => A.st.timer;
const hm = (ms) => { const d = new Date(ms); return C.fmtTime(`${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`); };
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const b = (label, on, cls, extra) => h('button', { type: 'button', class: 'fx-b ' + (cls || ''), onclick: on, ...(extra || {}) }, label);
const name = (tm) => { const t = task(tm.task); return t ? t.text : tm.objective || (tm.phase === 'break' ? 'Break' : 'Free focus'); };
const asked = () => { const id = opts().ask; return id ? A.st.focus.find((s) => s.id === id && T().ms - s.end < 12 * 36e5) || null : null; };
const save = (label) => { ui.save(label); repaint(); };

/* ------------------------------------------------------------------ the one timer */
function start(mins, id, objective, phase) {
  const t = task(id); brkOver = false; back = null; setOpt({ ask: '' });
  A.st.timer = K.newTimer({ mins, task: t ? t.id : '', objective, phase }, T().ms);
  if (t && !t.done && t.stage !== 'doing') t.stage = 'doing';
  wentAway = false; save(phase === 'break' ? 'Break' : 'Focus session');
}
/** the timer ran out: recorded once, wherever he was; asked how it went when he looks */
function settle() {
  const tm = tmr(), ms = T().ms; if (!K.isOver(tm, ms)) return false;
  const away = ms - tm.endsAt > 60000 || document.hidden;
  if (tm.phase === 'break') { A.st.timer = null; brkOver = !away; ui.save('Break over'); } else { close(tm, ms); wentAway = away; }
  if (!away || document.hidden) tell(tm.phase === 'break' ? 'Break is over' : `${tm.plan} min done`, name(tm));
  return true;
}
function close(tm, ms) {
  const t = task(tm.task), s = C.normSession(K.toSession(tm, ms, { title: t ? t.text : '' }));
  const mine = K.toSession(tm, ms) && K.record(A.st.focus, s);
  if (mine) { if (t) { t.actual = (t.actual || 0) + s.mins; C.hist(t, 'focus', `${s.mins} min`, ms); } setOpt({ ask: s.id }); }
  A.st.timer = null; ui.save('Focus session'); return mine ? s : null;
}
function stopNow() {
  const tm = tmr(), ms = T().ms; if (!tm) return;
  const keep = JSON.stringify(tm);
  if (tm.phase === 'break') { A.st.timer = null; brkOver = true; save('Break over'); return; }
  const s = close(tm, ms); wentAway = false;
  if (s) { back = { tm: keep, id: s.id }; repaint(); } else { note('Under a minute: not saved'); repaint(); if (!page) leave(); }
}
function forget(s) {
  A.st.focus = A.st.focus.filter((x) => x.id !== s.id); const t = task(s.task);
  if (t) { t.actual = Math.max(0, (t.actual || 0) - s.mins) || null; const i = t.history.map((x) => x.a).lastIndexOf('focus'); if (i >= 0) t.history.splice(i, 1); }
  setOpt({ ask: '' });
}
function keepGoing(s) { const tm = JSON.parse(back.tm); back = null; forget(s); if (tm.endsAt && tm.endsAt <= T().ms) tm.endsAt = T().ms + 1000; A.st.timer = tm; save('Focus session'); }
function tell(msg, body) {
  if (opts().chime && snd) snd.chime();
  if (snd && snd.playing()) snd.stop();
  try { if (navigator.vibrate) navigator.vibrate([60, 80, 60]); } catch (e) { /* not on iPhones */ }
  try { if (A.st.prefs.notify && 'Notification' in window && Notification.permission === 'granted') new Notification(msg, { body, tag: 'focus' }); } catch (e) { /* not allowed here */ }
}

/* ------------------------------------------------------------------ the beat: words and digits only, the ring draws itself */
function beat() {
  for (const e of slots) if (!e.isConnected) slots.delete(e);
  if (page && !page.isConnected) { page = null; shut(); }
  if (!slots.size && !page) { clearInterval(tick); tick = 0; return; }
  if (settle()) { repaint(); return; }
  if (document.hidden) return;
  const tm = tmr(), now = T();
  if (tm) {
    const left = K.leftMs(tm, now.ms), txt = K.clock(left);
    for (const e of slots) { const c = e.querySelector('[data-fx-clock]'); if (c && c.textContent !== txt) c.textContent = txt; const r = e.querySelector('[data-fx-arc]'); if (r) r.style.strokeDashoffset = String(100 - (K.doneMs(tm, now.ms) / K.planMs(tm)) * 100); }
    if (dlg) {
      const c = dlg.querySelector('.fx-clock'); if (c && c.textContent !== txt) { c.textContent = txt; c.classList.toggle('long', txt.length > 5); }
      if (ring) ring.set({ f: ringF(tm, now.ms) });
      document.title = `${txt} · ${tm.phase === 'break' ? 'Break' : 'Focus'}`;
      quiet(!!tm.endsAt && tm.phase !== 'break' && performance.now() - quietAt > 12000 && !dlg.contains(document.activeElement && document.activeElement.closest('input,textarea')) && !dlg.querySelector('.fx-pop'));
    }
  }
  if (now.min !== lastMin) { lastMin = now.min; if (!tm) for (const e of slots) line(e); if (dlg && tm && !tm.endsAt) { const e = dlg.querySelector('.fx-ends'); if (e) e.textContent = endsText(tm); } }
}
const wake = () => { if (!document.hidden) { if (api) beat(); lock(); } };
function on() { if (!tick) { tick = setInterval(() => { try { beat(); } catch (e) { console.warn('Focus', e); } }, 500); } }
function repaint() { for (const e of slots) line(e); if (page) draw(); }

/* ------------------------------------------------------------------ the slot: one line or nothing */
function line(el) {
  const now = T(), tm = tmr(), s = !tm && asked(), o = !tm && !s && K.offer(C, A.st, A.tasks, now.day, now.min);
  const key = tm ? `t${tm.start}${tm.endsAt ? 1 : 0}${name(tm)}` : s && now.ms - s.end < 3 * 36e5 ? `a${s.id}` : o ? `o${o.mins}${o.task.id}${o.task.text}${o.why}` : '';
  if (el.__fx === key && (key === '' || el.firstChild)) return; el.__fx = key; el.replaceChildren(); el.hidden = !key; if (!key) return;
  const go = () => api.go('x/focus');
  const row = (ic, small, big, fn, side, lab) => h('div', { class: 'fx-line' }, h('button', { type: 'button', class: 'fx-go', onclick: fn, 'aria-label': lab }, ic, h('span', { class: 'fx-w' }, h('small', {}, small), h('b', { text: big }))), side);
  if (tm) {
    const f = K.doneMs(tm, now.ms) / K.planMs(tm);
    el.appendChild(row(arc(f), [h('span', { class: 'tnum', 'data-fx-clock': '', text: K.clock(K.leftMs(tm, now.ms)) }), tm.endsAt ? (tm.phase === 'break' ? ' of your break left' : ' left') : ' left, paused'], name(tm), go,
      h('button', { type: 'button', class: 'fx-ico', 'aria-label': tm.endsAt ? 'Pause' : 'Go on', onclick: toggle }, sym(tm.endsAt ? 'pause' : 'play')), `Open the timer: ${name(tm)}`));
  } else if (key[0] === 'a') el.appendChild(row(h('i', { class: 'fx-dot' }, sym('check')), `${s.mins} min done. How did it go?`, s.title, go, null, `${s.mins} min done on ${s.title}. How did it go?`));
  else el.appendChild(row(h('i', { class: 'fx-dot' }, sym('play')), `Start ${o.mins} min on`, o.task.text, () => { sessionStorageDrop(); start(o.mins, o.task.id, ''); go(); }, h('button', { type: 'button', class: 'fx-ico', 'aria-label': 'Pick another task or length', onclick: go }, sym('dots')), `Start ${o.mins} minutes on ${o.task.text}`));
}
function toggle() { const tm = tmr(), ms = T().ms; if (!tm) return; if (tm.endsAt) K.pause(tm, ms); else K.resume(tm, ms); save(tm.endsAt ? 'Resumed' : 'Paused'); }
const sessionStorageDrop = () => { try { sessionStorage.removeItem(PICK); } catch (e) { /* private mode */ } };
const NS = 'http://www.w3.org/2000/svg', SYM = { play: 'M8.5 5.5v13l10-6.5z', pause: 'M9 6v12M15 6v12', check: 'M5.5 12.5l4 4L18.5 7.5', dots: 'M6 12h.01M12 12h.01M18 12h.01', down: 'M6 9.5l6 6 6-6', sound: 'M4.5 9.5v5h3.5l4.5 4v-13l-4.5 4zM16 9a4.2 4.2 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11', mute: 'M4.5 9.5v5h3.5l4.5 4v-13l-4.5 4zM16.5 9.8l4.4 4.4M20.9 9.8l-4.4 4.4', x: 'M7 7l10 10M17 7 7 17' };
function svg(kids) { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); for (const [t, a] of kids) { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); s.appendChild(e); } return s; }
const sym = (n) => { const s = svg([['path', { d: SYM[n] }]]); s.setAttribute('class', 'fx-s' + (n === 'dots' ? ' fat' : n === 'play' ? ' full' : '')); return s; };
const arc = (f) => { const s = svg([['circle', { cx: 12, cy: 12, r: 9.5, class: 'bg' }], ['circle', { cx: 12, cy: 12, r: 9.5, class: 'fg', pathLength: 100, 'stroke-dasharray': '100 100', 'stroke-dashoffset': 100 - f * 100, 'data-fx-arc': '' }]]); s.setAttribute('class', 'fx-arc'); return s; };

/* ------------------------------------------------------------------ the page: set up (in the planner's look), then the full screen */
function draw() {
  const tm = tmr(), s = !tm && asked();
  if (tm || s || brkOver) { open(); screen(tm, s); if (page && !page.firstChild) setup(); } else { shut(); setup(); }
}
function setup() {
  const now = T(), P = A.st.prefs, mins = K.cleanMins(P.pomo) || 25, nx = K.nextTask(C, A.st, A.tasks, now.day, now.min), r = K.room(C, A.st, A.tasks, now.day, now.min);
  let want = null; try { want = sessionStorage.getItem(PICK); } catch (e) { /* private mode */ } if (want) { sessionStorageDrop(); if (task(want)) pick = want; }
  if (pick == null || (pick && !(task(pick) && !task(pick).done))) pick = nx ? nx.id : '';
  const L = C.lists(A.tasks, now.day), near = [nx, ...L.overdue, ...L.today].filter((t) => t && !t.time && t.status !== 'waiting').sort((a, x) => (a === nx ? -1 : x === nx ? 1 : C.score(x, now.day) - C.score(a, now.day)));
  const show = [...new Set(near)].slice(0, 3); if (pick && !show.some((t) => t.id === pick)) { show.splice(show.length > 2 ? 2 : show.length, 1, task(pick)); }
  const rest = A.tasks.filter((t) => !t.done && t.status !== 'someday' && !show.includes(t)).sort(C.sortTasks).slice(0, 120);
  const radio = (id, big, small) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(pick === id), class: 'fx-pick', onclick: () => { pick = id; setup(); focusOn('.fx-pick[aria-checked="true"]'); } }, h('i'), h('span', {}, h('b', { text: big }), small ? h('small', { text: small }) : null));
  const why = (t) => [C.isOverdue(t, now.day) ? 'Overdue' : t.top === now.day ? 'Pinned today' : t.due === now.day ? 'Due today' : t.due ? 'Due ' + C.dayWord(t.due, now.day) : '', t.est ? C.fmtDur(t.est) : '', t.actual ? `${C.fmtDur(t.actual)} done` : ''].filter(Boolean).join(' · ');
  const other = !K.LENS.includes(mins), len = (v, big, small) => h('button', { type: 'button', role: 'radio', class: 'fx-len', 'aria-checked': String(v === mins), onclick: () => { P.pomo = v; ui.save(); setup(); focusOn('.fx-len[aria-checked="true"]'); } }, h('b', { text: big }), h('small', { text: small }));
  const go = b([sym('play'), h('span', { text: `Start ${mins} min` })], () => { if (opts().sound) sound(opts().sound); start(mins, pick, aim); aim = ''; }, 'pri big');
  const fit = r.on ? `${r.on} is on now.` : r.mins < 1440 && r.mins < mins + 30 && r.nextName ? (r.mins < mins ? `${r.nextName} starts in ${C.fmtDur(r.mins)}: a shorter one fits.` : `${r.nextName} starts in ${C.fmtDur(r.mins)}: this fits.`) : '';
  const kids = [
    h('section', { class: 'fx-set' }, h('h2', { id: 'fxQ', text: 'One thing. What is it?' }),
      h('div', { role: 'radiogroup', 'aria-labelledby': 'fxQ', class: 'fx-picks' }, show.map((t) => radio(t.id, t.text, why(t))), radio('', 'Something else', show.length ? 'Another task, or your own words' : 'No task is waiting today')),
      !pick && rest.length ? ui.select([['', `Pick from all tasks (${rest.length})`], ...rest.map((t) => [t.id, t.text])], '', (v) => { if (v) { pick = v; setup(); } }, { class: 'fx-sel', 'aria-label': 'Pick from all tasks' }) : null,
      h('input', { type: 'text', class: 'fx-aim', maxlength: '160', value: aim, autocomplete: 'off', 'aria-label': pick ? 'Done when (optional)' : 'What are you doing? (optional)', placeholder: pick ? 'Done when... (optional)' : 'In your own words (optional)', oninput: (e) => { aim = e.target.value; } }),
      h('div', { class: 'fx-lens', role: 'radiogroup', 'aria-label': 'Minutes' }, len(25, '25', 'min'), len(50, '50', 'min'), len(90, '90', 'min'), h('button', { type: 'button', class: 'fx-len', role: 'radio', 'aria-checked': String(other), onclick: otherLen }, h('b', { text: other ? String(mins) : 'Other' }), h('small', { text: other ? 'min' : '5 to 180' }))),
      fit ? h('p', { class: 'fx-fit', text: fit }) : null, go),
    numbers(now), history(), settings(),
  ];
  const y = window.scrollY; page.replaceChildren(h('div', { class: 'fx-page' }, kids)); if (window.scrollY !== y) window.scrollTo(0, y);
}
const focusOn = (q) => { const e = page && page.querySelector(q); if (e) e.focus({ preventScroll: true }); };
function otherLen() {
  ui.sheet('How many minutes?', (body) => {
    const i = h('input', { type: 'number', inputmode: 'numeric', min: '5', max: '180', value: String(A.st.prefs.pomo || 25), 'aria-label': 'Minutes, 5 to 180' }), bad = h('p', { class: 'wc-meta', role: 'status' });
    const ok = () => { const v = K.cleanMins(i.value); if (!v) { bad.textContent = 'Between 5 and 180 minutes.'; i.focus(); return; } A.st.prefs.pomo = v; ui.save(); ui.closeSheet(); if (page) setup(); };
    i.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); ok(); } });
    body.append(h('div', { class: 'f' }, i), bad, h('div', { class: 'sh-foot' }, h('button', { type: 'button', class: 'btn pri', onclick: ok }, 'Use it')));
  });
}

/* ------------------------------------------------------------------ the numbers, each with its count */
function numbers(now) {
  const F = A.st.focus, S = K.score(F, now.ms), R = K.streak(C, F, now.day), W = K.lastDays(C, F, now.day, 7);
  if (!K.real(F).length) return h('p', { class: 'fx-none', text: 'Your streak and focus score show here after your first sessions.' });
  const mx = Math.max(50, ...W.days.map((x) => x.mins));
  return h('section', { class: 'fx-num' },
    h('div', { class: 'fx-two' },
      h('div', {}, h('small', { text: 'Focus score' }), S.pct == null ? h('b', { class: 'dim', text: `${S.n} of ${S.n + S.need}` }) : h('b', { text: String(S.pct) }),
        h('p', { text: S.pct == null ? `sessions so far. The score starts at ${K.SCORE.need}.` : `${S.did} of ${S.plan} planned minutes done in your last ${S.n} sessions.${S.before ? ` The ${S.before.n} before: ${S.before.pct}.` : ''}` })),
      h('div', {}, h('small', { text: 'Streak' }), h('b', { text: R.n ? plural(R.n, 'day') : '0 days' }),
        h('p', { text: !R.n ? 'Finish one session today to start one.' : (R.risk ? 'Yesterday was missed. One today keeps it.' : R.today ? 'Today is in.' : 'One finished session keeps it today.') + (R.forgiven ? ` ${plural(R.forgiven, 'missed day')} forgiven.` : '') }))),
    h('div', { class: 'fx-week', role: 'img', 'aria-label': `Finished focus in the last 7 days: ${C.fmtDur(W.mins)} in ${plural(W.sessions, 'session')}` }, W.days.map(({ d, mins: v }) => { const i = h('i', { class: v ? 'on' : '' }); i.style.setProperty('--v', String(v / mx)); return h('div', { class: d === now.day ? 'now' : '' }, h('em', { text: v ? C.fmtDurS(v) : '' }), h('u', {}, i), h('span', { text: C.WD[C.dow(d)].slice(0, 3) })); })),
    h('p', { class: 'fx-src', text: `${W.mins ? C.fmtDur(W.mins) : 'Nothing'} finished in 7 days${W.sessions ? ` (${plural(W.sessions, 'session')})` : ''}. A session is finished when it ran to the end or the task got done. Your own timer, on this phone.` }));
}
function history() {
  const H = K.real(A.st.focus).slice(-20).reverse(); if (!H.length) return null;
  const word = { done: 'Task done', progress: 'Made progress', stuck: 'Got stuck' };
  return h('details', { class: 'wc-fold fx-fold' }, h('summary', {}, h('span', { class: 'ft' }, h('b', { text: 'Past sessions' }), h('span', { text: H.length < 20 ? String(H.length) : 'last 20' })), chev()),
    h('div', { class: 'wc-fold-b' }, H.map((s) => h('div', { class: 'fx-past' }, h('b', { text: s.title }), h('small', { text: [C.dayWord(C.dayOf(new Date(s.start)), T().day), hm(s.start), C.fmtDur(s.mins) + (s.full ? '' : ` of ${s.plan}`), word[s.outcome]].filter(Boolean).join(' · ') }), s.notes ? h('small', { text: s.notes }) : null))));
}
const chev = () => { const s = sym('down'); s.setAttribute('class', 'fx-s chev'); return s; };
function sw(label, small, key, fn) { const v = !!opts()[key]; return h('button', { type: 'button', role: 'switch', 'aria-checked': String(v), class: 'fx-sw', onclick: (e) => { const n = !opts()[key]; setOpt({ [key]: n }); e.currentTarget.setAttribute('aria-checked', String(n)); if (fn) fn(n); } }, h('span', {}, h('b', { text: label }), h('small', { text: small })), h('i')); }
const canWake = () => 'wakeLock' in navigator;
const switches = () => [
  sw('Soft notes at the end', 'Off until you turn it on. A locked phone cannot play them.', 'chime', (v) => { if (v) withSound((s) => { s.unlock(); s.chime(); }); }),
  canWake() ? sw('Keep the screen on', 'Only while the timer is open.', 'wake', () => lock()) : null];
const settings = () => h('details', { class: 'wc-fold fx-fold' }, h('summary', {}, h('span', { class: 'ft' }, h('b', { text: 'Sound and screen' })), chev()), h('div', { class: 'wc-fold-b' }, switches()));

/* ------------------------------------------------------------------ the full screen */
function open() {
  if (dlg) return;
  dlg = h('dialog', { class: 'plx-focus', 'aria-label': 'Focus timer' }); dlg.addEventListener('cancel', (e) => { e.preventDefault(); if (dlg.querySelector('.fx-pop')) pop(); else leave(); });
  const poke = () => { quietAt = performance.now(); if (ring) ring.touch(); if (dlg && dlg.classList.contains('quiet')) { quiet(false); return true; } return false; };
  dlg.addEventListener('pointerdown', poke); dlg.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') poke(); }); dlg.addEventListener('focusin', poke);
  dlg.addEventListener('keydown', (e) => { poke(); if (e.key === ' ' && !e.target.closest('input,textarea,button,select')) { e.preventDefault(); toggle(); } });
  const cv = h('canvas', { class: 'fx-ring', 'aria-hidden': 'true' });
  dlg.append(h('div', { class: 'fx-top' }), h('div', { class: 'fx-stage' }, cv, h('div', { class: 'fx-in' })), h('div', { class: 'fx-low' }));
  document.body.appendChild(dlg); try { dlg.showModal(); } catch (e) { dlg.setAttribute('open', ''); }
  document.documentElement.classList.add('fx-open'); title0 = document.title; quietAt = performance.now(); lock();
  const mine = dlg; import('./focus-scene.js?v=1').then((m) => { if (dlg !== mine) return; ring = m.scene(cv); ringState(); ring.jump(); }).catch((e) => console.warn('Focus: no ring', e));
}
function shut() {
  if (!dlg) return; if (ring) ring.end(); ring = null; dlg.remove(); dlg = null; document.documentElement.classList.remove('fx-open'); if (title0) document.title = title0;
  lock(); if (snd) snd.stop();
}
/** back to the planner; the timer goes on and its line is on Today */
function leave() { if (leaving) return; leaving = true; try { brkOver = false; shut(); page = null; api.go('daily'); } finally { leaving = false; } }
/** work gathers the ring, a break lets it go again */
const ringF = (tm, ms) => { const f = K.doneMs(tm, ms) / K.planMs(tm); return tm.phase === 'break' ? 1 - f : f; };
function ringState() {
  if (!ring) return; const tm = tmr(), s = !tm && asked(), ms = T().ms;
  if (tm) ring.set({ secs: tm.plan * 60, f: ringF(tm, ms), phase: tm.phase, paused: !tm.endsAt });
  else if (s) { ring.set({ secs: s.plan * 60, f: s.full ? 1 : Math.min(1, s.mins / s.plan), phase: 'work', paused: false }); if (s.full) ring.finish(); } else ring.set({ f: 0, phase: 'break', paused: false });
}
const quiet = (q) => { if (dlg && dlg.classList.contains('quiet') !== q) dlg.classList.toggle('quiet', q); };
async function lock() {
  const tm = A && tmr(), want = !!(dlg && tm && tm.endsAt && opts().wake && !document.hidden && canWake());
  try { if (want && !wl) { const x = await navigator.wakeLock.request('screen'); if (!dlg || wl) { x.release(); return; } wl = x; x.addEventListener('release', () => { if (wl === x) wl = null; }); } else if (!want && wl) { const x = wl; wl = null; x.release(); } } catch (e) { wl = null; /* low battery or not allowed: the phone decides */ }
}
const endsText = (tm) => (tm.endsAt ? `Ends ${hm(tm.endsAt)}` : `Paused · would end ${hm(T().ms + tm.left)}`);

function screen(tm, s) {
  const key = tm ? `t${tm.start}|${tm.endsAt ? 1 : 0}|${tm.plan}|${tm.distractions.length}|${tm.objective}` : s ? `s${s.id}|${s.outcome}|${s.distractions.length}|${back ? 1 : 0}|${done0 ? 1 : 0}` : 'b';
  ringState(); lock(); if (dlg.__key === key) return; const fresh = (dlg.__key || '')[0] !== key[0]; dlg.__key = key; quiet(false); quietAt = performance.now();
  const top = dlg.querySelector('.fx-top'), mid = dlg.querySelector('.fx-in'), low = dlg.querySelector('.fx-low'), typing = low.querySelector('.fx-park input'), kept = typing ? typing.value : '', had = typing && typing === document.activeElement;
  dlg.dataset.on = tm ? tm.phase : s ? 'done' : 'break';
  const x = h('button', { type: 'button', class: 'fx-tb', onclick: () => (s ? finishUp(s) : leave()) }, sym(tm ? 'down' : 'x'), h('span', { text: tm ? 'Today' : 'Close' }));
  const sb = tm && tm.phase !== 'break' ? h('button', { type: 'button', class: 'fx-tb end', id: 'fxSnd', onclick: () => pop(soundPop) }, sym(snd && snd.playing() ? 'sound' : 'mute'), h('span', { text: soundWord() })) : null;
  top.replaceChildren(...[x, sb].filter(Boolean));
  if (tm) running(tm, mid, low, kept, had); else if (s) after(s, mid, low); else breakDone(mid, low);
  if (fresh) { const f = dlg.querySelector('[data-first]'); if (f) f.focus({ preventScroll: true }); }
}
function running(tm, mid, low, kept, had) {
  const txt = K.clock(K.leftMs(tm, T().ms)), t = task(tm.task), brk = tm.phase === 'break';
  mid.replaceChildren(h('div', { class: 'fx-clock' + (txt.length > 5 ? ' long' : ''), role: 'timer', 'aria-live': 'off', text: txt }), h('p', { class: 'fx-ends', text: endsText(tm) }));
  const main = b([sym(tm.endsAt ? 'pause' : 'play'), h('span', { text: tm.endsAt ? 'Pause' : 'Go on' })], toggle, 'main', { 'data-first': '' });
  const what = h('div', { class: 'fx-what' }, h('h2', { text: brk ? 'Look away. Stand up.' : name(tm) }), t && tm.objective ? h('p', { text: 'Done when: ' + tm.objective }) : null);
  const more = b('+5 min', () => { if (K.extend(tmr(), 5)) save('5 more minutes'); else note('180 minutes is the most'); }), fin = b(brk ? 'End' : 'Finish', stopNow, '', brk ? { 'aria-label': 'End the break' } : null);
  let park = null;
  if (!brk) {
    const i = h('input', { type: 'text', maxlength: '120', autocomplete: 'off', enterkeyhint: 'done', placeholder: 'A thought? Park it here', 'aria-label': 'Park a thought for later', value: kept || '' }), n = tm.distractions.length;
    park = h('form', { class: 'fx-park', onsubmit: (e) => { e.preventDefault(); const v = C.clip(i.value, 120), m = tmr(); if (!v || !m) { i.blur(); return; } if (m.distractions.length >= 30) { note('30 is the most in one session'); return; } i.value = ''; m.distractions.push(v); save('Thought parked'); } }, i, h('button', { type: 'submit', class: 'fx-b' }, 'Park'), h('p', { class: 'fx-parked', role: 'status', text: n ? `${plural(n, 'thought')} parked. You get ${n === 1 ? 'it' : 'them'} back at the end.` : '' }));
    if (had) setTimeout(() => i.focus({ preventScroll: true }), 0);
  }
  low.replaceChildren(...[what, h('div', { class: 'fx-ctl' }, more, main, fin), park].filter(Boolean));
}
let done0 = null;   // { id, tasks } right after "Task done", for its undo
function finishUp() { back = null; done0 = null; setOpt({ ask: '' }); leave(); }
function after(s, mid, low) {
  const t = task(s.task), D = K.dayTotal(C, A.st.focus, C.dayOf(new Date(s.start))), early = !s.full, st = K.streak(C, A.st.focus, T().day);
  mid.replaceChildren(h('div', { class: 'fx-big', text: `${s.mins} min` }), h('p', { class: 'fx-ends', text: early ? `of ${s.plan}, stopped early` : 'done' }));
  const say = (o) => () => {
    const x = A.st.focus.find((q) => q.id === s.id); if (!x) return; back = null;
    if (o === 'done' && t && !t.done) { done0 = { id: s.id, was: x.outcome, tasks: JSON.stringify(A.tasks) }; C.complete(A.tasks, t.id, T().ms, T().day); }
    x.outcome = o; save(o === 'done' ? 'Task done' : 'Session');
  };
  const undo = () => { const x = A.st.focus.find((q) => q.id === s.id), d = done0; done0 = null; if (d) A.tasks = C.normTasks(JSON.parse(d.tasks)); if (x) x.outcome = d ? d.was : ''; save('Session'); };
  const o = s.outcome, locked = o === 'done' && t, ans = (v, l) => h('button', { type: 'button', class: 'fx-b ans', 'aria-pressed': String(o === v), onclick: say(v), ...(v === 'done' ? { 'data-first': '' } : {}) }, l);
  const keep = (text) => { const x = A.st.focus.find((q) => q.id === s.id), m = C.makeTask({ text, status: 'inbox' }, T().ms); if (m) A.tasks.push(m); return x; };
  const drop = (i, add) => { const x = A.st.focus.find((q) => q.id === s.id); if (add) keep(x.distractions[i]); x.distractions.splice(i, 1); save(add ? 'Kept in Later' : 'Thought dropped'); };
  const brk = K.breakFor(s.plan, A.st.prefs.brk), N = s.distractions.length;
  low.replaceChildren(...[
    h('div', { class: 'fx-what' }, h('h2', { text: s.title }), h('p', { text: [wentAway ? `It ended at ${hm(s.end)} while you were away.` : `${hm(s.start)} to ${hm(s.end)}.`, D.n > 1 ? `${C.fmtDur(D.mins)} today in ${D.n} sessions.` : '', st.n > 1 && st.today ? `${st.n} days running.` : ''].filter(Boolean).join(' ') })),
    locked ? h('div', { class: 'fx-ticked' }, sym('check'), h('span', { text: 'Task done and ticked off' }), done0 && done0.id === s.id ? b('Undo', undo, 'txt') : null)
      : h('div', { class: 'fx-ans', role: 'group', 'aria-label': 'How did it go?' }, h('p', { text: 'How did it go?' }), ans('done', t ? 'Task done' : 'Done'), ans('progress', 'Progress'), ans('stuck', 'Stuck')),
    o === 'stuck' ? h('label', { class: 'fx-why' }, h('span', { text: 'What is in the way?' }), h('input', { type: 'text', maxlength: '300', value: s.notes, autocomplete: 'off', onchange: (e) => { const x = A.st.focus.find((q) => q.id === s.id); if (x) { x.notes = C.clip(e.target.value, 300); ui.save('Session note'); } } })) : null,
    N ? h('div', { class: 'fx-back' }, h('div', { class: 'fx-bh' }, h('p', { text: `You parked ${plural(N, 'thought')}` }), N > 1 ? b('Keep all', () => { const x = A.st.focus.find((q) => q.id === s.id); x.distractions.forEach(keep); x.distractions = []; save('Kept in Later'); }, 'txt') : null),
      s.distractions.map((q, i) => h('div', { class: 'fx-th' }, h('span', { text: q }), b('Keep', () => drop(i, true), 'txt', { 'aria-label': `Keep in Later: ${q}` }), h('button', { type: 'button', class: 'fx-ico', 'aria-label': `Drop: ${q}`, onclick: () => drop(i, false) }, sym('x'))))) : null,
    h('div', { class: 'fx-ctl two' }, b(`Take ${brk} min off`, () => { back = null; done0 = null; start(brk, '', '', 'break'); }, 'main'), b('Back to Today', finishUp)),
    h('div', { class: 'fx-small' }, back && back.id === s.id ? b('I am not finished, go on', () => keepGoing(s), 'txt') : null, b("Don't count it", () => { if (done0) undo(); forget(s); back = null; done0 = null; save('Session not counted'); if (page && !dlg) focusOn('.fx-pick'); }, 'txt')),
  ].filter(Boolean));
}
function breakDone(mid, low) {
  const now = T(), last = K.real(A.st.focus).slice(-1)[0], o = K.offer(C, A.st, A.tasks, now.day, now.min, last && last.task);
  mid.replaceChildren(h('div', { class: 'fx-big', text: 'Ready' }), h('p', { class: 'fx-ends', text: 'Break over' }));
  low.replaceChildren(h('div', { class: 'fx-what' }, h('h2', { text: o ? o.task.text : 'Nothing is waiting' }), h('p', { text: o ? (o.why || (last && last.task === o.task.id ? 'Go on where you were' : 'Next on your list')) : 'Pick something, or call it done for now.' })),
    h('div', { class: 'fx-ctl two' }, o ? b([sym('play'), h('span', { text: `Start ${o.mins} min` })], () => { if (opts().sound) sound(opts().sound); start(o.mins, o.task.id, ''); }, 'main', { 'data-first': '' }) : b('Pick something', () => { brkOver = false; repaint(); }, 'main', { 'data-first': '' }), b('Back to Today', leave)));
}
function note(text) { const host = dlg || null; if (!host) { api.toast(text); return; } let n = host.querySelector('.fx-note'); if (n) n.remove(); n = h('p', { class: 'fx-note', role: 'status', text }); host.appendChild(n); setTimeout(() => n.remove(), 3000); }

/* ------------------------------------------------------------------ sounds: a tap starts them, and only a tap */
const soundWord = () => { const p = snd && snd.playing(); return p ? K.SOUNDS.find((x) => x[0] === p)[1] : 'Sound off'; };
/* the module is fetched when the page opens, so the tap itself can start the sound (an iPhone wants it inside the tap) */
let sndP = null;
const warm = () => (sndP = sndP || import('./focus-sound.js?v=1').then((m) => { snd = m; m.volume(opts().vol); return m; }).catch(() => null));
const withSound = (fn) => { if (snd) fn(snd); else warm().then((m) => m && fn(m)); };
function sound(kind) { withSound((s) => { s.volume(opts().vol); s.play(kind); setTimeout(soundTop, 60); setTimeout(soundTop, 500); }); }
function soundTop() { const e = dlg && dlg.querySelector('#fxSnd'); if (e) e.replaceChildren(sym(snd && snd.playing() ? 'sound' : 'mute'), h('span', { text: soundWord() })); }
function pop(build) {
  const old = dlg && dlg.querySelector('.fx-pop'); if (old) { old.remove(); const e = dlg.querySelector('#fxSnd'); if (e) e.focus({ preventScroll: true }); return; } if (!dlg || !build) return;
  const p = h('div', { class: 'fx-pop', role: 'group', 'aria-label': 'Sound and screen' }); build(p); dlg.appendChild(p); const f = p.querySelector('button'); if (f) f.focus({ preventScroll: true });
}
function soundPop(p) {
  const now = (snd && snd.playing()) || '';
  p.append(h('div', { class: 'fx-snds', role: 'radiogroup', 'aria-label': 'Sound' }, K.SOUNDS.map(([v, l]) => h('button', { type: 'button', role: 'radio', class: 'fx-b', 'aria-checked': String(v === now), onclick: (e) => { setOpt({ sound: v }); sound(v); p.querySelectorAll('.fx-snds button').forEach((x) => x.setAttribute('aria-checked', String(x === e.currentTarget))); } }, l))),
    h('label', { class: 'fx-vol' }, h('span', { text: 'Volume' }), h('input', { type: 'range', min: '0', max: '100', value: String(Math.round(opts().vol * 100)), oninput: (e) => { const v = e.target.value / 100; setOpt({ vol: v }); if (snd) snd.volume(v); } })),
    ...switches().filter(Boolean), b('Close', () => pop(), 'wide'));
}

/* ------------------------------------------------------------------ the module */
function look() {   // its own css, once
  if (document.querySelector('link[data-plx-css="focus"]')) return;
  document.head.appendChild(h('link', { rel: 'stylesheet', 'data-plx-css': 'focus', href: new URL('./focus.css?v=1', import.meta.url).href }));
}
function take(a) {
  api = a; ui = a.ui; C = a.C; h = ui.h; A = ui.A; if (!A || !h || !C) throw new Error('Focus needs the planner store');
  st0 = st0 || a.store('focus', DEF); look();
}
document.addEventListener('visibilitychange', wake); addEventListener('pageshow', wake);
addEventListener('hashchange', () => { if (dlg && !/^#\/?x\/focus/.test(location.hash)) { page = null; shut(); } });

export default {
  id: 'focus', title: 'Focus', line: 'One task, one timer, full screen', slots: ['today-mid'], order: 10,
  async mount(el, a) { take(a); el.dataset.plxMod = 'focus'; slots.add(el); on(); settle(); el.__fx = null; line(el); },
  update(a) { if (a && a.ui) take(a); if (!A) return; if (a && a.el && a.slot !== 'page' && !slots.has(a.el)) { a.el.dataset.plxMod = 'focus'; slots.add(a.el); a.el.__fx = null; on(); }   // the host keeps the place while another page shows
    const hit = settle(), f = document.activeElement; if (hit || !page || dlg || !f || !page.contains(f) || !f.closest('input,select')) repaint(); else for (const e of slots) line(e); },   // never redraws under his typing
  unmount(a) { if (a && a.el) slots.delete(a.el); for (const e of slots) if (!e.isConnected) slots.delete(e); if (page && !page.isConnected) { page = null; shut(); } },
  closePage() { page = null; shut(); },
  glance() { if (!A) return ''; const tm = tmr(); return tm ? `${K.clock(K.leftMs(tm, T().ms))} left on ${name(tm)}` : ''; },
  fold: false,
  async page(el, a) { take(a); el.dataset.plxMod = 'focus'; page = el; const want = String(a.path || '').split('/')[0]; if (want && task(want) && !task(want).done) pick = want;   // x/focus/<task id>
    page.replaceChildren(); if (dlg) dlg.__key = ''; on(); warm(); settle(); draw(); },
};
