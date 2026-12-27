/* HABITS AND ROUTINES (wave 12-26, lane p-habits): one line on Today, everything else on #x/habits.
 * One habit list, one log: the planner's own (A.st.habits, A.st.habitLog), written through the planner's own save, so its Undo works.
 * Only the routines' order and the sleep / energy check-ins live in api.store('habits') (shape: habits-core.js). Nothing leaves the phone.
 * The run rule is the planner's (C.habitStats): one missed day is forgiven, two in a row end it. */
import * as K from './habits-core.js?v=1';

let api = null, U = null, C = null, A = null, store = null, slotEl = null, pageEl = null, offStore = null, offMin = null, slotKey = '';
let last = null;                                  // { id, at }: the habit just ticked, named for a moment in the line
let mapOf = '', openAll = false;                  // the heat map's habit ('' = all), the comparisons unfolded
let cache = { key: '', val: null };

const T = () => U.now();
const S = () => K.normStore(store.get());
const live = () => A.st.habits.filter((x) => !x.archived);
const habit = (id) => A.st.habits.find((x) => x.id === id);
const pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const mins = (m) => (m ? `${m} min` : '');
const time = (hm) => C.fmtTime(hm);
const span = (a, b) => { const x = time(a), y = time(b); return x.slice(-2) === y.slice(-2) ? `${x.slice(0, -3)} to ${y}` : `${x} to ${y}`; };
const calm = () => { try { return document.documentElement.classList.contains('oly-off') || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } };

function use(a) {
  api = a; U = a.ui; C = a.C; A = U.A;
  if (!store) { store = a.store('habits', K.BLANK); if (store.on) offStore = store.on(() => redraw()); }
}
/** the part's own css, once */
let styled = null;
const style = () => styled || (styled = new Promise((ok) => {
  const href = new URL('habits.css?v=2', import.meta.url).href; if ([...document.styleSheets].some((x) => x.href === href)) { ok(); return; }
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; l.onload = l.onerror = () => ok(); document.head.appendChild(l);
}));
/* ---------- writing ---------- */
const put = (s) => { store.set(K.normStore(s)); };
function commit(msg, undo) { U.commit(msg || '', undo); redraw(); }
/** tick or untick one habit on one day, in the planner's own log */
function tick(id, day, wait) {
  const x = habit(id), L = A.st.habitLog; if (!x) return;
  const on = !(L[day] && L[day][id]);
  if (on) { (L[day] = L[day] || {})[id] = 1; if (x.created && day < x.created) x.created = day; } else { delete L[day][id]; if (!Object.keys(L[day]).length) delete L[day]; }
  last = on && day === T().day ? { id, at: Date.now() } : null;
  U.commit('');
  if (on && wait && !calm()) setTimeout(redraw, 260); else redraw();
  if (on && day === T().day) {
    const g = K.groups(live(), A.st.habitLog, S(), day, T().min).find((q) => q.r && q.steps.some((s) => s.h.id === id));
    if (g && g.done === g.steps.length) U.toast(`${g.r.name} routine done`);
  }
}
function setCheck(day, k, v) {
  const s = S(), c = { ...(s.checks[day] || {}) }; if (v == null || c[k] === v) delete c[k]; else c[k] = v;
  if (Object.keys(c).length) s.checks[day] = c; else delete s.checks[day];
  put(s); redraw();
}
function addHabit(name, o) {
  const x = C.normHabit({ name, per: (o && o.per) || 'day', target: (o && o.target) || 7, created: T().day });
  if (!x) { U.toast('Give the habit a name'); return null; }
  if (live().some((y) => y.name.toLowerCase() === x.name.toLowerCase())) { U.toast(`${x.name} is already on the list`); return null; }
  if (A.st.habits.length >= C.MAX.habits) { U.toast(`${C.MAX.habits} habits is the limit. Delete one from the finished list first.`); return null; }
  A.st.habits.push(x); if (o && o.routine) put(K.assign(S(), x.id, o.routine, o.m || 0));
  commit(`${x.name} added`); return x;
}

/* ---------- drawing ---------- */
/** redraw in place: the focused control keeps the focus, the page keeps its scroll */
function paint(el, kids) {
  const f = el.contains(document.activeElement) && document.activeElement.dataset ? document.activeElement.dataset.k : '';
  el.replaceChildren(...kids.filter(Boolean));
  if (f) { const b = [...el.querySelectorAll('[data-k]')].find((x) => x.dataset.k === f); if (b) b.focus({ preventScroll: true }); }
}
function redraw() {
  if (slotEl && slotEl.isConnected) drawSlot();
  if (pageEl && pageEl.isConnected) drawPage();
}
function drawSlot() {
  const h = U.h, t = T(), l = K.slotLine(live(), A.st.habitLog, S(), t.day, t.min); slotKey = lineKey(l);
  slotEl.classList.add('plx-habits'); if (!l) { slotEl.replaceChildren(); return; }
  if (l.kind === 'routine') {
    const x = l.next.h, bits = [`${l.name}`, `${l.done} of ${l.n}`, l.left ? `${l.left} min left` : ''].filter(Boolean).join(' · ');
    paint(slotEl, [h('div', { class: 'hb-line' },
      keyed(U.wcCheck(false, `Done: ${x.name}`, () => tick(x.id, t.day, true), { round: true }), 'line'),
      h('button', { type: 'button', class: 'hb-say', 'data-k': 'open', 'aria-label': `${l.name} routine, ${l.done} of ${l.n} done. Next: ${x.name}. Open habits`, onclick: () => api.go('x/habits') }, h('b', { text: x.name }), h('span', { text: bits })),
      h('span', { class: 'hb-pips', 'aria-hidden': 'true' }, Array.from({ length: Math.min(8, l.n) }, (_, i) => h('i', { class: i < l.done ? 'on' : '' }))))]);
    return;
  }
  const room = slotEl.clientWidth || 360, cap = Math.max(3, Math.floor((room - 118) / 46)), show = l.items.length <= cap ? l.items : l.items.slice(0, cap - 1), more = l.items.length - show.length;
  const fresh = last && Date.now() - last.at < 2500 ? habit(last.id) : null;
  paint(slotEl, [h('div', { class: 'hb-line' },
    h('button', { type: 'button', class: 'hb-say', 'data-k': 'open', 'aria-label': `Habits, ${l.done} of ${l.n} done today. Open habits`, onclick: () => api.go('x/habits') },
      h('b', { text: fresh ? fresh.name : 'Habits' }), h('span', { text: l.done >= l.n ? 'All done' : fresh ? 'Done' : `${l.done} of ${l.n}` })),
    h('div', { class: 'hb-dots', role: 'group', 'aria-label': 'Habits today' }, show.map((s) => h('button', { type: 'button', class: 'hb-dot' + (s.on ? ' on' : '') + (fresh && fresh.id === s.h.id ? ' just' : ''), 'data-k': 'd' + s.h.id, 'aria-pressed': String(s.on), 'aria-label': s.h.name, title: s.h.name, onclick: () => tick(s.h.id, t.day) }, h('i', {}, U.icon(K.iconOf(s.h.name))))),
      more > 0 ? h('button', { type: 'button', class: 'hb-dot more', 'data-k': 'more', 'aria-label': `${more} more habits`, onclick: () => api.go('x/habits') }, h('i', { text: '+' + more })) : null))]);
  if (fresh) { const at = last.at; setTimeout(() => { if (last && last.at === at) { last = null; if (slotEl && slotEl.isConnected) drawSlot(); } }, 2500); }
}
const lineKey = (l) => (l ? l.kind + (l.id || '') + (l.next ? l.next.h.id : '') + l.done + '/' + l.n : '');
const chev = () => { const s = U.icon('chev-d'); s.setAttribute('class', 'chev'); return s; };
const keyed = (b, k) => { b.dataset.k = k; return b; };

function drawPage() {
  const h = U.h; pageEl.classList.add('plx-habits');
  if (!live().length) { paint(pageEl, [h('div', { class: 'hb-page' }, h('div', { class: 'hb-main' }, emptyPanel()), h('div', { class: 'hb-side' }, checkPanel(), oldPanel()))]); return; }
  paint(pageEl, [h('div', { class: 'hb-page' }, h('div', { class: 'hb-main' }, todayPanel()), h('div', { class: 'hb-side' }, checkPanel(), mapPanel(), togetherPanel(), oldPanel()))]);
}
function emptyPanel() {
  const h = U.h, p = U.wcPanel({ title: 'Start with one', id: 'hbToday' });
  p.append(h('p', { class: 'hb-lead', text: 'Pick one small thing you want to do most days. Tap one, or write your own.' }),
    h('div', { class: 'hb-chips' }, ['Gym', 'Read 10 pages', 'Walk 20 min', 'Journal 3 lines', 'No phone in bed', 'Drink water'].map((n) => h('button', { type: 'button', class: 'hb-chip', onclick: () => addHabit(n) }, U.icon(K.iconOf(n)), n))),
    U.wcBtn('Write my own', () => newHabit(''), '', 'plus'));
  return p;
}
function ring(done, n) {
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), r = 27, len = 2 * Math.PI * r;
  s.setAttribute('viewBox', '0 0 64 64'); s.setAttribute('class', 'hb-ring'); s.setAttribute('aria-hidden', 'true');
  for (const [c, off] of [['bg', 0], ['fg', len * (1 - (n ? done / n : 0))]]) { const e = document.createElementNS(NS, 'circle'); for (const [k, v] of [['cx', 32], ['cy', 32], ['r', r], ['class', c], ['stroke-dasharray', len.toFixed(1)], ['stroke-dashoffset', off.toFixed(1)]]) e.setAttribute(k, v); s.appendChild(e); }
  return U.h('span', { class: 'hb-ringbox' }, s, U.h('b', { text: String(done), 'aria-hidden': 'true' }));
}
function todayPanel() {
  const h = U.h, t = T(), s = S(), G = K.groups(live(), A.st.habitLog, s, t.day, t.min), all = G.flatMap((g) => g.steps);
  const done = all.filter((x) => x.on).length, n = all.filter((x) => K.due(x.h, A.st.habitLog, t.day)).length, cur = G.find((g) => g.r && g.now && g.done < g.steps.length), next = (cur ? cur.steps : all).find((x) => !x.on && K.due(x.h, A.st.habitLog, t.day));
  const p = h('section', { class: 'wc-panel hb-today', id: 'hbToday', 'aria-label': 'Habits today' }, h('div', { class: 'hb-hero' }, ring(done, n),
    h('div', { class: 'hb-herot' }, h('h3', { text: done >= n ? 'All done today' : `${done} of ${n} done` }),
      h('p', { text: done >= n ? 'Nothing left. See you tomorrow.' : next ? `Next: ${next.h.name}${cur && cur.left ? `. ${cur.left} min left in ${cur.r.name}` : ''}` : `${pl(n - done, 'habit')} to go` }))));
  const yd = C.addDays(t.day, -1), miss = live().filter((x) => x.per === 'day' && (!x.created || x.created <= yd) && !K.did(A.st.habitLog, yd, x.id));
  for (const g of G) {
    const box = h('div', { class: 'hb-group' + (g.r && g.now ? ' now' : '') });
    if (g.r) box.appendChild(h('div', { class: 'hb-gh' }, h('div', {}, h('b', { text: g.r.name }), h('span', { text: [span(g.r.from, g.r.to), g.steps.length ? `${g.done} of ${g.steps.length}` : '', mins(g.steps.reduce((a, x) => a + x.m, 0))].filter(Boolean).join(' · ') })),
      h('button', { type: 'button', class: 'hb-ib', 'data-k': 'r' + g.r.id, 'aria-label': `Change the ${g.r.name} routine`, title: 'Change', onclick: () => editRoutine(g.r.id) }, U.icon('sliders'))));
    else if (G.length > 1) box.appendChild(h('div', { class: 'hb-gh' }, h('div', {}, h('b', { text: 'Any time' }))));
    if (!g.steps.length) box.appendChild(U.wcBtn('Add the first step', () => editRoutine(g.r.id), 'soft', 'plus'));
    box.appendChild(h('ul', { class: 'wc-list' }, g.steps.map((x) => row(x, t, miss))));
    p.appendChild(box);
  }
  p.appendChild(h('div', { class: 'hb-acts' }, U.wcBtn('Add habit', () => newHabit(''), '', 'plus', { 'data-k': 'add' }), U.wcBtn('New routine', () => newRoutine(), 'soft', 'layers', { 'data-k': 'newr' })));
  if (miss.length) p.appendChild(h('button', { type: 'button', class: 'hb-link', 'data-k': 'yday', onclick: () => daySheet(yd) }, 'Forgot to tick yesterday?'));
  p.appendChild(h('p', { class: 'hb-note', text: K.RULE + (live().some((x) => x.per === 'week') ? ' ' + K.RULE_WEEK : '') }));
  return p;
}
function row(x, t, miss) {
  const h = U.h, id = x.h.id, R = K.runs(x.h, A.st.habitLog, t.day), wk = K.weekCount(A.st.habitLog, id, t.day), from = C.addDays(t.day, -6);
  const run = x.h.per === 'week' ? `${wk} of ${x.h.target} this week${R.now ? ` · ${pl(R.now, 'week')} in a row` : ''}` : R.now ? `${R.now}-day run` : 'Starts today';
  const risk = !x.on && x.h.per === 'day' && R.now > 1 && miss.some((m) => m.id === id);
  return h('li', { class: 'wc-row hb-row' + (x.on ? ' done' : '') }, keyed(U.wcCheck(x.on, (x.on ? 'Undo: ' : 'Done: ') + x.h.name, () => tick(id, t.day, true), { round: true }), 't' + id),
    h('button', { type: 'button', class: 'main', 'data-k': 'h' + id, 'aria-label': `${x.h.name}, ${run}. Open`, onclick: () => openHabit(id) }, h('span', { class: 't', text: x.h.name }), h('span', { class: 'wc-meta' + (risk ? ' risk' : ''), text: [risk ? 'Missed yesterday. Today saves it' : run, risk ? '' : mins(x.m)].filter(Boolean).join(' · ') })),
    h('span', { class: 'hb-wk', 'aria-hidden': 'true' }, [0, 1, 2, 3, 4, 5, 6].map((k) => { const d = C.addDays(from, k); return h('i', { class: (K.did(A.st.habitLog, d, id) ? 'on' : '') + (x.h.created && d < x.h.created ? ' pre' : '') + (d === t.day ? ' td' : '') }); })));
}
/* ---------- sleep and energy ---------- */
function checkRows(day, words) {
  const h = U.h, c = S().checks[day] || {}, whole = c.sleep == null ? null : Math.floor(c.sleep), half = c.sleep != null && c.sleep % 1 > 0;
  const nums = [4, 5, 6, 7, 8, 9, 10];
  return [h('div', { class: 'hb-q' }, h('b', { text: words ? 'Slept the night before' : 'Slept last night' }), h('span', { text: c.sleep == null ? 'Tap the hours' : K.hours(c.sleep) }),
    h('button', { type: 'button', class: 'hb-half', 'data-k': 'half' + day, 'aria-pressed': String(half), 'aria-label': 'Add half an hour', disabled: c.sleep == null, onclick: () => setCheck(day, 'sleep', half ? whole : whole + 0.5) }, '+ 30 min')),
  h('div', { class: 'hb-opts seven', role: 'group', 'aria-label': 'Hours slept' }, nums.map((n) => h('button', { type: 'button', 'data-k': 's' + n + day, 'aria-pressed': String(whole === n), 'aria-label': `${n} hours`, onclick: () => setCheck(day, 'sleep', whole === n ? null : n) }, String(n)))),
  h('div', { class: 'hb-q' }, h('b', { text: 'Energy' }), h('span', { text: c.energy ? `${c.energy} of 5` : words ? 'How was the day?' : 'How is today?' })),
  h('div', { class: 'hb-opts five', role: 'group', 'aria-label': 'Energy' }, [1, 2, 3, 4, 5].map((n) => h('button', { type: 'button', 'data-k': 'e' + n + day, 'aria-pressed': String(c.energy === n), 'aria-label': `${n} of 5, ${K.ENERGY[n]}`, onclick: () => setCheck(day, 'energy', n) }, h('i', { class: 'lv', 'aria-hidden': 'true' }, [1, 2, 3, 4, 5].map((q) => h('u', { class: q <= n ? 'on' : '' }))), K.ENERGY[n])))];
}
function checkPanel() {
  const h = U.h, t = T(), p = U.wcPanel({ icon: 'bed', title: 'Sleep and energy', id: 'hbCheck' }), R = K.recent(S().checks, t.day, 14);
  p.append(...checkRows(t.day));
  if (R.nSleep >= 3 || R.nEnergy >= 3) {
    p.append(h('div', { class: 'hb-fort', role: 'img', 'aria-label': `Last 14 days: ${R.sleep == null ? 'no sleep written' : `${K.num1(R.sleep)} hours of sleep on average over ${R.nSleep} nights`}, ${R.energy == null ? 'no energy written' : `energy ${K.num1(R.energy)} of 5 over ${R.nEnergy} days`}` },
      R.days.map((x) => { const b = h('i', { class: 'bar' + (x.sleep == null ? ' no' : '') }), o = h('span', { class: x.d === t.day ? 'td' : '', title: `${C.dayShort(x.d)}${x.sleep != null ? `, slept ${K.hours(x.sleep)}` : ''}${x.energy ? `, energy ${x.energy} of 5` : ''}` }, b, x.energy ? h('i', { class: 'en', text: String(x.energy) }) : h('i', { class: 'en no', text: '·' })); b.style.setProperty('--v', String(x.sleep == null ? 0.04 : Math.min(1, x.sleep / 10))); return o; })),
    h('p', { class: 'hb-note', text: [`Last 14 days`, R.sleep == null ? '' : `${K.num1(R.sleep)} h a night (${pl(R.nSleep, 'night')})`, R.energy == null ? '' : `energy ${K.num1(R.energy)} of 5 (${pl(R.nEnergy, 'day')})`].filter(Boolean).join(' · ') + '. Bars are sleep, the numbers under them energy.' }));
  } else p.appendChild(h('p', { class: 'hb-note', text: 'Two taps a day. After a few days the last two weeks show here.' }));
  return p;
}
/* ---------- the heat map ---------- */
function mapPanel() {
  const h = U.h, t = T(), H = live(); if (mapOf && !H.some((x) => x.id === mapOf)) mapOf = '';
  const first = H.map((x) => K.startOf(x, A.st.habitLog, t.day)).sort()[0] || t.day, room = Math.max(280, Math.min(560, (innerWidth >= 900 ? 340 : pageEl.clientWidth) - 36) - 30), fit = Math.floor(room / 18);
  const weeks = Math.min(fit, Math.max(10, Math.ceil((K.between(K.monday(first), t.day) + 1) / 7) + 1)), M = K.heat(H, A.st.habitLog, t.day, weeks, mapOf);
  const flat = M.flat().filter((x) => !x.later && x.n), d30 = flat.filter((x) => x.d > C.addDays(t.day, -30)), done = d30.reduce((a, x) => a + x.done, 0), n = d30.reduce((a, x) => a + x.n, 0);
  const p = U.wcPanel({ icon: 'calgrid', title: 'Every day', side: n ? `${Math.round((done / n) * 100)}% in 30 days` : null, id: 'hbMap' });
  if (H.length > 1) p.appendChild(h('div', { class: 'hb-pick', role: 'group', 'aria-label': 'Which habit' }, [['', 'All'], ...H.map((x) => [x.id, x.name])].map(([v, l]) => h('button', { type: 'button', 'data-k': 'm' + v, 'aria-pressed': String(v === mapOf), onclick: () => { mapOf = v; drawPage(); } }, l))));
  const grid = h('span', { class: 'hb-heat', 'aria-hidden': 'true' }), mons = h('span', { class: 'hb-mons', 'aria-hidden': 'true' }); grid.style.setProperty('--w', String(weeks)); mons.style.setProperty('--w', String(weeks));
  let lab = -9; M.forEach((w, i) => { const m = Number(w[0].d.slice(5, 7)), was = i ? Number(M[i - 1][0].d.slice(5, 7)) : 0; if (m !== was && i - lab >= 3 && (i || w[0].d.slice(5, 7) === C.addDays(w[0].d, 14).slice(5, 7))) { const b = h('i', { text: C.MON[m - 1] }); b.style.gridColumn = `${i + 1} / span 3`; mons.appendChild(b); lab = i; } });
  for (const w of M) for (const x of w) grid.appendChild(h('i', { class: 'l' + K.level(x.p) + (x.d === t.day ? ' td' : '') }));
  p.append(h('button', { type: 'button', class: 'hb-map', 'data-k': 'map', 'aria-label': `The last ${weeks} weeks${mapOf ? ` of ${habit(mapOf).name}` : ''}: ${done} of ${n} done in 30 days. Open a day to fix it`, onclick: (e) => {
    const r = grid.getBoundingClientRect(); let d = C.addDays(t.day, -1);
    if (e.clientX && e.clientX >= r.left && e.clientY >= r.top) { const w = M[Math.min(weeks - 1, Math.floor(((e.clientX - r.left) / r.width) * weeks))], c = w[Math.min(6, Math.max(0, Math.floor(((e.clientY - r.top) / r.height) * 7)))]; d = c.d > t.day ? t.day : c.d; }
    daySheet(d);
  } }, h('span', { class: 'hb-days', 'aria-hidden': 'true' }, ['Mon', '', 'Wed', '', 'Fri', '', 'Sun'].map((x) => h('i', { text: x }))), h('span', { class: 'hb-mapin' }, mons, grid)),
  h('div', { class: 'hb-legend' }, h('span', { text: 'Tap a day to fix it' }), h('span', { class: 'k', 'aria-hidden': 'true' }, mapOf ? ['Missed', h('i', { class: 'l0' }), h('i', { class: 'l4' }), 'Done'] : ['None', [0, 1, 2, 3, 4].map((l) => h('i', { class: 'l' + l })), 'All'])));
  if (mapOf) p.appendChild(U.wcMore(`Open ${habit(mapOf).name}`, () => openHabit(mapOf)));
  return p;
}
/* ---------- what goes together ---------- */
const UNIT = { energy: (v) => `${K.num1(v)} of 5`, sleep: (v) => `${K.num1(v)} h`, tasks: (v) => K.num1(v) };
const ASK = { energy: 'Energy that day', sleep: 'Sleep that night', tasks: 'Tasks finished that day' };
function doneByDay() { const o = {}; for (const t of A.tasks) if (t.done && t.doneAt) { const d = C.dayOf(new Date(t.doneAt)); o[d] = (o[d] || 0) + 1; } return o; }
function together() {
  const t = T(), s = S(), done = doneByDay(), key = t.day + JSON.stringify([live().map((x) => [x.id, x.name, x.created]), { ...A.st.habitLog, [t.day]: 0 }, s.checks, done]);
  if (cache.key !== key) cache = { key, val: K.together(live(), A.st.habitLog, s.checks, done, t.day) };
  return cache.val;
}
function pair(r) {
  const h = U.h, top = { energy: 5, sleep: 10, tasks: Math.max(r.yes, r.no, 1) }[r.what];
  const line = (label, v, n, on) => { const b = h('i', { class: on ? 'on' : '' }); b.style.setProperty('--v', String(Math.max(0.02, Math.min(1, v / top)))); return h('div', { class: 'hb-pl' }, h('span', { class: 'a', text: label }), h('span', { class: 'v' }, h('b', { text: UNIT[r.what](v) }), ` · ${pl(n, 'day')}`), h('span', { class: 'b', 'aria-hidden': 'true' }, b)); };
  return h('li', { class: 'hb-pair' }, h('div', { class: 'hb-ph' }, h('b', { text: ASK[r.what] }), U.wcChip(r.clear ? 'Stands out' : 'May be chance', r.clear ? 'blue' : '')), line(r.label1, r.yes, r.nYes, true), line(r.label0, r.no, r.nNo, false));
}
function togetherPanel() {
  const h = U.h, G = together(), p = U.wcPanel({ icon: 'scale', title: 'What goes together', id: 'hbTogether' });
  const rows = G.ready.map((r) => pair(r));
  if (rows.length) {
    const top = Math.min(2, G.ready.filter((r) => r.clear).length);   // only what stands out is open; the rest folds
    p.appendChild(top ? h('ul', { class: 'hb-pairs' }, rows.slice(0, top)) : h('p', { class: 'hb-lead', text: 'Nothing stands out yet.' }));
    if (rows.length > top) { const d = h('details', { class: 'wc-subfold', open: openAll }, h('summary', { 'data-k': 'all' }, top ? `${rows.length - top} more` : `See ${pl(rows.length, 'comparison')}`, U.icon('chev-d')), h('ul', { class: 'hb-pairs' }, rows.slice(top))); d.addEventListener('toggle', () => { openAll = d.open; }); p.appendChild(d); }
  } else {
    const w = G.waiting[0]; p.append(h('p', { class: 'hb-lead', text: 'Too few days yet.' }),
      h('p', { class: 'hb-note', text: w && (w.nYes || w.nNo) ? `Closest: ${ASK[w.what].toLowerCase()}. ${w.label1}: ${w.nYes}. ${w.label0}: ${w.nNo}. Each side needs ${K.MIN_N}.` : `Write sleep and energy for a while. Each side of a comparison needs ${K.MIN_N} days.` }));
  }
  p.appendChild(h('p', { class: 'hb-note', text: `Together is not because. Both can have the same cause. Counted over ${K.LOOK_BACK} days, at least ${K.MIN_N} on each side. "Stands out" also passed a check against luck.` }));
  return p;
}
function oldPanel() {
  const h = U.h, X = A.st.habits.filter((x) => x.archived); if (!X.length) return null;
  return h('details', { class: 'wc-fold hb-old' }, h('summary', {}, U.icon('folder'), h('span', { class: 'ft' }, h('b', { text: 'Put away' }), h('span', { text: pl(X.length, 'habit') })), chev()), h('div', { class: 'wc-fold-b' }, h('ul', { class: 'wc-list' }, X.map((x) => h('li', { class: 'wc-row' }, h('span', { class: 'main' }, h('span', { class: 't', text: x.name })), U.wcBtn('Bring back', () => { habit(x.id).archived = false; commit(`${x.name} is back`); }, 'soft sm'))))));
}

/* ---------- sheets ---------- */
const again = () => { redraw(); U.repaintSheet(); };
/** one day: every habit that was on the list then, and that day's sleep and energy */
function daySheet(day0) {
  let day = day0;
  U.sheet('Fix a day', (b) => {
    const h = U.h, t = T(), H = live(); b.classList.add('plx-habits');
    b.append(h('div', { class: 'hb-dayhead' }, h('button', { type: 'button', class: 'hb-ib', 'aria-label': 'The day before', onclick: () => { day = C.addDays(day, -1); U.repaintSheet(); } }, U.icon('chev-l')), h('b', { text: day === t.day ? 'Today' : C.dayLong(day) }), h('button', { type: 'button', class: 'hb-ib', 'aria-label': 'The day after', disabled: day >= t.day, onclick: () => { day = C.addDays(day, 1); U.repaintSheet(); } }, U.icon('chev-r'))),
      h('ul', { class: 'wc-list' }, H.map((x) => { const on = K.did(A.st.habitLog, day, x.id); return h('li', { class: 'wc-row' }, U.wcCheck(on, (on ? 'Undo: ' : 'Done: ') + x.name, () => { tick(x.id, day); setTimeout(() => U.repaintSheet(), on || calm() ? 0 : 260); }, { round: true }), h('span', { class: 'main' }, h('span', { class: 't', text: x.name }), x.created && x.created > day && !on ? h('span', { class: 'wc-meta', text: `On the list since ${C.dayShort(x.created)}` }) : null)); })),
      ...checkRows(day, day !== t.day));
    b.querySelectorAll('.hb-opts button, .hb-half').forEach((x) => x.addEventListener('click', () => U.repaintSheet()));
  });
}
const routineOf = (id) => S().routines.find((r) => r.steps.some((s) => s.h === id));
function newHabit(routineId) {
  U.textSheet('New habit', [{ k: 'name', label: 'What do you want to keep doing?', max: 80, placeholder: 'e.g. Read 10 pages' },
    { k: 'n', label: 'How often', value: '7', options: [['7', 'Every day'], ...[6, 5, 4, 3, 2, 1].map((n) => [String(n), n === 1 ? 'Once a week' : `${n} times a week`])] },
    ...(S().routines.length ? [{ k: 'r', label: 'Part of a routine', value: routineId || '', options: [['', 'No, any time of day'], ...S().routines.map((r) => [r.id, r.name])] }] : [])],
  (v) => { const n = Number(v.n), x = addHabit(v.name, { per: n === 7 ? 'day' : 'week', target: n, routine: v.r || '' }); if (!x) return false; setTimeout(() => U.repaintSheet(), 0); return true; }, { saveLabel: 'Add habit' });
}
function openHabit(id) {
  let month = T().day.slice(0, 7);
  U.sheet('Habit', (b) => {
    const h = U.h, x = habit(id), t = T(); if (!x) return; b.classList.add('plx-habits');
    const R = K.runs(x, A.st.habitLog, t.day), start = K.startOf(x, A.st.habitLog, t.day), r = routineOf(id), wd = K.weekdays(x, A.st.habitLog, t.day), unit = x.per === 'week' ? 'week' : 'day';
    let d30 = 0, n30 = 0; for (let k = 0; k < 30; k++) { const d = C.addDays(t.day, -k); if (d < start && !K.did(A.st.habitLog, d, id)) continue; n30++; if (K.did(A.st.habitLog, d, id)) d30++; }
    b.appendChild(h('input', { type: 'text', maxlength: '80', class: 'hb-name', 'aria-label': 'Habit name', value: x.name, onchange: (e) => { const v = C.clip(e.target.value, 80); if (v) { habit(id).name = v; commit(''); } else e.target.value = x.name; } }));
    b.appendChild(h('div', { class: 'hb-stats' }, [[R.now, `${unit}${R.now === 1 ? '' : 's'} now`], [R.best, 'longest run'], [`${d30} of ${n30}`, 'last 30 days']].map(([v, l]) => h('div', {}, h('b', { text: String(v) }), h('span', { text: l })))));
    if (wd) b.appendChild(h('p', { class: 'hb-note', text: `Holds best on ${C.WDL[wd.best.w]} (${wd.best.k} of ${wd.best.n}). Slips most on ${C.WDL[wd.worst.w]} (${wd.worst.k} of ${wd.worst.n}).` }));
    /* the month: tap a day to tick or untick it */
    const [y, m] = month.split('-').map(Number), first = `${month}-01`, lead = (C.dow(first) + 6) % 7, len = C.daysInMonth(y, m), step = (q) => { const v = new Date(Date.UTC(y, m - 1 + q, 1)); month = v.toISOString().slice(0, 7); U.repaintSheet(); };
    b.append(h('div', { class: 'hb-dayhead' }, h('button', { type: 'button', class: 'hb-ib', 'aria-label': 'The month before', onclick: () => step(-1) }, U.icon('chev-l')), h('b', { text: `${C.MONL[m - 1]} ${y}` }), h('button', { type: 'button', class: 'hb-ib', 'aria-label': 'The month after', disabled: month >= t.day.slice(0, 7), onclick: () => step(1) }, U.icon('chev-r'))),
      h('div', { class: 'hb-cal' }, ['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((w) => h('span', { 'aria-hidden': 'true', text: w })), Array.from({ length: lead }, () => h('span', {})), Array.from({ length: len }, (_, i) => { const d = `${month}-${String(i + 1).padStart(2, '0')}`, on = K.did(A.st.habitLog, d, id); return h('button', { type: 'button', class: (on ? 'on' : '') + (d === t.day ? ' td' : '') + (d < start ? ' pre' : ''), disabled: d > t.day, 'aria-pressed': String(on), 'aria-label': `${C.dayLong(d)}${on ? ', done' : ''}`, onclick: () => { tick(id, d); U.repaintSheet(); } }, h('i', { text: String(i + 1) })); })));
    b.appendChild(h('div', { class: 'f2' }, U.field('How often', U.select([['7', 'Every day'], ...[6, 5, 4, 3, 2, 1].map((n) => [String(n), n === 1 ? 'Once a week' : `${n} times a week`])], x.per === 'day' ? '7' : String(x.target), (v) => { const q = habit(id); q.per = v === '7' ? 'day' : 'week'; q.target = Number(v); commit(''); U.repaintSheet(); })),
      S().routines.length ? U.field('Routine', U.select([['', 'Any time of day'], ...S().routines.map((q) => [q.id, q.name])], r ? r.id : '', (v) => { put(K.assign(S(), id, v)); again(); })) : h('span')));
    b.appendChild(h('p', { class: 'hb-note', text: x.per === 'week' ? K.RULE_WEEK : K.RULE }));
    b.appendChild(h('div', { class: 'sh-foot' }, U.btn('Put away', () => { habit(id).archived = true; U.closeSheet(); commit(`${x.name} put away. Its days are kept`); }), U.btn('Delete', () => { const undo = U.snap(); A.st.habits = A.st.habits.filter((q) => q.id !== id); U.closeSheet(); commit(`${x.name} deleted`, undo); }, 'danger')));
  });
}
function newRoutine() {
  const p = A.st.prefs || {}, wake = C.toMin(p.wake) ?? 420, bed = C.toMin(p.sleep) ?? 1320, hm = C.toHm, have = S().routines.map((r) => r.name);
  const opts = [['Morning', wake - 30, wake + 180, 'coffee', 'From when you wake'], ['Gym', 960, 1200, 'dumbbell', 'Bag, workout, shower'], ['Evening', bed - 150, bed + 60, 'bed', 'Close the day, get to bed']].filter((o) => !have.includes(o[0]));
  const make = (name, a, z) => { const s = S(); if (s.routines.length >= 6) { U.toast('6 routines is the limit'); return; } const id = C.newId('r'); s.routines.push({ id, name, from: hm(a), to: hm(z), days: 'all', steps: [] }); put(s); U.closeSheet(); redraw(); editRoutine(id); };
  U.sheet('New routine', (b) => {
    const h = U.h; b.classList.add('plx-habits');
    b.append(h('p', { class: 'hb-note', text: 'A routine is a few habits in order. At its hours Today shows the next step.' }), h('ul', { class: 'wc-list hb-opt' }, [...opts, ['My own', 720, 900, 'plus', 'Any name, any hours']].map(([n, a, z, ic, s]) => h('li', {}, h('button', { type: 'button', onclick: () => make(n === 'My own' ? 'My routine' : n, a, z) }, U.icon(ic), h('span', {}, h('b', { text: n }), h('small', { text: n === 'My own' ? s : `${span(hm(a), hm(z))}. ${s}` })))))));
  });
}
function editRoutine(id) {
  U.sheet('Routine', (b) => {
    const h = U.h, s = S(), r = s.routines.find((x) => x.id === id); if (!r) return; b.classList.add('plx-habits');
    const by = new Map(live().map((x) => [x.id, x])), ids = new Set(by.keys()), steps = r.steps.filter((x) => by.has(x.h)), total = steps.reduce((a, x) => a + x.m, 0);
    const set = (k, v) => { const q = S(), x = q.routines.find((z) => z.id === id); if (!x) return; x[k] = v; put(q); redraw(); };
    b.append(h('input', { type: 'text', maxlength: '40', class: 'hb-name', 'aria-label': 'Routine name', value: r.name, onchange: (e) => { const v = C.clip(e.target.value, 40); if (v) set('name', v); else e.target.value = r.name; } }));
    b.appendChild(steps.length ? h('ol', { class: 'wc-list hb-steps' }, steps.map((x, i) => { const q = by.get(x.h); return h('li', { class: 'wc-row' }, h('span', { class: 'main' }, h('span', { class: 't', text: `${i + 1}. ${q.name}` })),
      U.select([0, 1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 90, ...([0, 1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 90].includes(x.m) ? [] : [x.m])].map((n) => [n, n ? `${n} min` : 'No time']), x.m, (v) => { put(K.assign(S(), x.h, id, Number(v))); again(); }, { 'aria-label': `Minutes for ${q.name}` }),
      h('button', { type: 'button', class: 'hb-ib', 'data-up': '1', 'aria-label': `Move ${q.name} up`, disabled: !i, onclick: () => { put(K.moveStep(S(), id, x.h, -1, ids)); again(); } }, U.icon('chev-d')),
      h('button', { type: 'button', class: 'hb-ib', 'aria-label': `Take ${q.name} out of the routine`, onclick: () => { put(K.assign(S(), x.h, '')); again(); } }, U.icon('x'))); }))
      : h('p', { class: 'hb-lead', text: 'No steps yet. Tap a habit to put it in, in the order you do them.' }));
    const free = live().filter((x) => !steps.some((q) => q.h === x.id));
    b.appendChild(h('div', { class: 'hb-chips' }, free.map((x) => h('button', { type: 'button', class: 'hb-chip', onclick: () => { put(K.assign(S(), x.id, id, 0)); again(); } }, U.icon('plus'), x.name)), h('button', { type: 'button', class: 'hb-chip line', onclick: () => newHabit(id) }, U.icon('pen'), 'New habit')));
    b.appendChild(h('div', { class: 'f2' }, U.field('From', h('input', { type: 'time', value: r.from, 'aria-label': 'From', onchange: (e) => { if (e.target.value) set('from', e.target.value.slice(0, 5)); } })), U.field('Until', h('input', { type: 'time', value: r.to, 'aria-label': 'Until', onchange: (e) => { if (e.target.value) set('to', e.target.value.slice(0, 5)); } }))));
    b.appendChild(U.field('Days', U.select(K.DAYS, r.days, (v) => { set('days', v); U.repaintSheet(); })));
    const title = `${r.name} routine`, on = A.st.events.some((e) => e.title === title && e.repeat !== 'none');
    if (total && r.days !== 'weekends') b.appendChild(on ? h('p', { class: 'hb-note', text: `On your calendar as "${title}".` }) : U.btn(`Block ${C.fmtDur(total)} on my calendar`, () => {
      const day = r.days === 'weekdays' && [0, 6].includes(C.dow(T().day)) ? C.addDays(C.weekStart(T().day), 7) : T().day, a = C.toMin(r.from), ev = C.normEvent({ title, cal: 'personal', day, start: r.from, end: C.toHm(Math.min(1439, a + total)), repeat: r.days === 'weekdays' ? 'weekdays' : 'daily' });
      if (ev) { A.st.events.push(ev); commit(`${title}: ${time(ev.start)} to ${time(ev.end)}`); U.repaintSheet(); } }));
    b.appendChild(h('div', { class: 'sh-foot' }, U.btn('Done', () => U.closeSheet(), 'pri'), U.btn('Delete routine', () => { const was = S(), q = S(); q.routines = q.routines.filter((x) => x.id !== id); put(q); U.closeSheet(); redraw(); U.toast(`${r.name} deleted. Its habits stay`, () => { const z = S(); z.routines = was.routines; put(z); redraw(); }); }, 'danger')));
  });
}

export default {
  id: 'habits', title: 'Habits', line: 'Routines, runs, sleep and energy', slots: ['today-mid'], fold: false, order: 50,
  async mount(el, a) {
    await style(); use(a); slotEl = el; drawSlot(); if (offMin) offMin();
    offMin = a.bus && a.bus.on ? a.bus.on('minute', () => { const t = T(), k = lineKey(K.slotLine(live(), A.st.habitLog, S(), t.day, t.min)); if (k !== slotKey) drawSlot(); }) : null;   // the routine of the hour comes and goes by itself
  },
  update(a) { if (a) use(a); redraw(); },
  unmount() { if (typeof offMin === 'function') offMin(); if (typeof offStore === 'function') offStore(); offMin = offStore = store = slotEl = null; },
  async page(el, a) { await style(); use(a); pageEl = el; drawPage(); if (a.path === 'sleep') { const c = el.querySelector('#hbCheck'); if (c) c.scrollIntoView({ block: 'start' }); } },
  updatePage(a) { use(a); redraw(); },   // an Undo or another tab: the open page follows
  closePage() { pageEl = null; },
};
