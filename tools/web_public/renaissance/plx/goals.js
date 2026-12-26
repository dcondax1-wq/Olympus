/* GOALS (planner part, wave 12-26, lane p-goals): every goal is a road from its first day to its date. Next step first, then how far, on time or not, a forecast that
 * says what it rests on, and what each month, week and day of it holds. $ goals can follow real numbers on this phone (Money entries, payouts, the PC report).
 * Reads the planner through api.ui.A; the numbers are goals-core.js, the picture goals-scene.js. Opening it changes nothing in his plan. */
import * as K from './goals-core.js?v=1';
import { show } from './goals-scene.js?v=1';
import * as F from '../fincore.js?v=1';

if (!document.querySelector('link[data-plx-goals]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./goals.css?v=1', import.meta.url).href; l.dataset.plxGoals = ''; document.head.appendChild(l); }

const MON3 = (C, d) => C.MON[Number(d.slice(5, 7)) - 1], up1 = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const linksOf = (api) => api.store('goals', { links: {} }), logOf = (api) => api.store('goals.log', {});
function mainId() { try { const m = (JSON.parse(localStorage.getItem('ren.planner.exec')) || {}).main; return m && m.kind === 'goal' ? String(m.id) : ''; } catch (e) { return ''; } }

/** everything the numbers need, read fresh */
function ctx(api) {
  const A = api.ui.A, money = F.load();
  return { tasks: A.tasks, goals: A.st.goals, projects: A.st.projects, fin: money.goals.length ? money.goals : A.fin, paid: A.paid, accts: { lit: A.M && A.M.lit, atlas: A.M && A.M.atlas }, links: linkMap(api), log: logOf(api).get(), money, day: api.now().day };
}
/** a link counts only while the goal still measures a number: an Undo in the planner undoes the link with it */
function linkMap(api) { const L = linksOf(api).get().links || {}, out = {}; for (const g of api.ui.A.st.goals) if (L[g.id] && g.metric === 'number') out[g.id] = L[g.id]; return out; }
/** note the numbers that carry no dates of their own (on this phone, not in the plan), so a forecast has something to rest on later */
function keep(api, X) {
  const log = X.log, rows = X.goals.filter((g) => !g.done && !g.archived).map((g) => [g, K.measure(g, X, api.C)]).filter(([g, m]) => m.cur != null && m.per !== 'month' && m.unit !== 'steps' && !(X.links[g.id])).map(([g, m]) => [g.id, m.cur]);
  const next = K.record(log, rows, X.day); if (next !== log) { X.log = next; logOf(api).set(next); }
  return X;
}
const look = (api) => { const X = keep(api, ctx(api)), L = K.roads(X, api.C, mainId()); return { X, ...L }; };

/* ------------------------------------------------------------------ small pieces */
const chip = (ui, p) => (p ? ui.wcChip(p.word, p.tone) : null);
/** a road seen from the side: first day .. date, blue = done, the bar = today, dots = milestones */
function lane(api, R, title) {
  const h = api.ui.h, t = R.time;
  return h('div', { class: 'gr-lane', role: 'img', 'aria-label': `${title}: ${R.pct == null ? 'nothing counted yet' : R.pct + '% done'}${t == null ? '' : `, ${Math.round(t)}% of the time used`}` },
    h('i', { class: 'fill', style: `width:${R.pct || 0}%` }), R.gates.length <= 24 ? R.gates.map((g) => h('i', { class: 'gate', style: `left:${g.at}%` })) : null,
    R.stops.filter((s) => s.at != null).map((s) => h('i', { class: 'stop' + (s.done ? ' on' : ''), style: `left:${s.at}%` })), t == null ? null : h('i', { class: 'now', style: `left:${t}%` }));
}
function addToday(api, g, text) {
  const { ui, C } = api, A = ui.A, x = C.makeTask({ text, goal: g.id, status: 'today', dept: g.dept }, api.now().ms); if (!x) return; A.tasks.push(x); ui.commit('On today\'s list');
}
function doToday(api, id) {
  const { ui, C } = api, A = ui.A, t = A.tasks.find((x) => x.id === id), T = api.now(); if (!t) return;
  if (t.due && t.due !== T.day) t.top = T.day; else C.setStatus(A.tasks, [id], 'today', T.ms); ui.commit('On today\'s list');
}
function askStep(api, g) {
  api.sheet({ title: 'Next step', build: (b, close) => {
    b.append(api.ui.h('p', { class: 'lead', text: `The next small thing for "${g.title}". Add a day if you like: "call the printer fri 3pm".` }), api.ui.quickAdd({ goal: g.id, status: 'today', id: 'grAdd', placeholder: 'e.g. send one proposal tomorrow', onadd: () => close() }));
    setTimeout(() => { const i = document.getElementById('grAdd'); if (i) i.focus(); }, 60);
  } });
}
/** the next step as one row: tick it, or put it on today, or write it */
function stepRow(api, g, X, big, shown) {
  const { ui, C } = api, h = ui.h, s = K.nextStep(g, X, C), gid = s.goal || g.id, key = s.kind === 'none' ? '' : s.kind + (s.id || s.text), was = shown && key && shown.get(key);
  if (was) return h('p', { class: 'gr-same' }, ui.ico('link', 'sm'), h('span', { text: `Same next step as "${was}"` }));   // a goal and the goal it serves: the step is written once
  if (shown && key) shown.set(key, g.title);
  const tick = s.kind === 'task' ? ui.wcCheck(false, 'Done: ' + s.text, () => ui.toggleDone(s.id)) : s.kind === 'milestone' ? ui.wcCheck(false, 'Done: ' + s.text, () => tickStone(api, gid, s.id)) : h('span', { class: 'gr-dot', 'aria-hidden': 'true' }, ui.ico(s.kind === 'none' ? 'plus' : 'flag'));
  const words = [h('small', { text: big ? 'Next step' : 'Next' }), h('b', { text: s.text }), h('span', { class: 'wc-meta' + (s.late ? ' late' : ''), text: s.why + (s.est ? ` · ${C.fmtDurS(s.est)}` : '') })];
  const main = s.kind === 'task' ? h('button', { type: 'button', class: 'tx', onclick: () => ui.openTask(s.id) }, words) : h('div', { class: 'tx' }, words);
  const act = s.kind === 'task' ? (s.today ? null : ui.wcBtn('Do today', () => doToday(api, s.id), 'soft sm')) : s.kind === 'words' ? ui.wcBtn('Put on today', () => addToday(api, X.goals.find((x) => x.id === gid) || g, s.text), big ? 'sm' : 'soft sm') : s.kind === 'none' ? ui.wcBtn('Write it', () => askStep(api, g), big ? 'sm' : 'soft sm') : null;
  return h('div', { class: 'gr-next wc-row' + (big ? ' big' : '') }, tick, main, act);
}
function tickStone(api, gid, mid) { const g = api.ui.A.st.goals.find((x) => x.id === gid), m = g && g.milestones.find((x) => x.id === mid); if (!m) return; m.done = !m.done; api.ui.commit(m.done ? 'Milestone done' : 'Milestone open again'); }

/* ------------------------------------------------------------------ the picture */
function scene(api, g, R, tall) {
  const { ui, C } = api, T = api.now().day, box = ui.h('div', { class: 'gr-scene' + (tall ? ' tall' : ''), role: 'img', 'aria-label': `The road of ${g.title}. ${R.pct == null ? 'Nothing counted yet' : R.pct + '% done'}${R.time == null ? '' : `, ${Math.round(R.time)}% of the time used`}${R.end ? ', finish ' + C.dayShort(R.end) : ''}` });
  const words = []; if (R.end) words.push({ at: 100, text: K.dayMd(R.end, T, C), cls: 'fin', wide: 74, gap: 20 });
  if (R.pct != null && R.pct < 100) words.push({ at: R.pct, text: `${R.pct}% done`, cls: 'you', wide: 80, tall: 26 });
  if (R.time != null && R.left > 0) words.push({ at: R.time, text: 'Today', cls: 'now', wide: 46, tall: 24, gap: 18 });
  for (const s of R.gates) if (s.at < 86) words.push({ at: s.at, text: MON3(C, s.day), cls: 'mon', wide: 30, gap: 17 });
  requestAnimationFrame(() => { if (box.isConnected) show(box, { id: g.id, pct: R.pct, time: R.time, behind: (K.pace(R) || {}).word === 'Behind', gates: R.gates.map((x) => x.at), stops: R.stops.filter((s) => s.at != null), words }, api); });
  return box;
}

/* ------------------------------------------------------------------ one goal on the overview */
function card(api, g, X, shown, first) {
  const { ui, C } = api, h = ui.h, R = K.road(g, X, C), p = K.pace(R), n = K.needed(R), s = h('section', { class: 'wc-panel gr-card' + (first ? ' first' : ''), 'aria-label': g.title });
  s.append(h('button', { type: 'button', class: 'gr-head', 'data-f': 'g' + g.id, onclick: () => api.go('x/goals/' + g.id) }, h('span', { class: 'tt' }, h('b', { text: g.title }), h('span', { class: 'wc-meta', text: [R.m.text, R.end ? `by ${K.dayMd(R.end, X.day, C)}` : 'no date yet'].join(' · ') })), chip(ui, p), ui.ico('chev-r', 'sm')));
  s.append(first ? scene(api, g, R) : lane(api, R, g.title));
  if (first && n) s.append(h('p', { class: 'gr-need', text: n.text + '.' }));
  s.append(stepRow(api, g, X, false, shown)); return s;
}
function overview(el, api) {
  const { ui, C } = api, h = ui.h, V = look(api);
  if (!V.list.length) {
    const e = ui.wcPanel({ icon: 'target', title: 'Your first road' });
    e.append(h('p', { class: 'plx-lead', text: 'Write one goal and a date. It becomes a road: what to do today, this week and each month until you are there.' }), h('div', { class: 'plx-btns' }, ui.wcBtn('Write a goal', () => newGoal(api), '', 'plus'))); el.append(e); return;
  }
  if (V.vision.length && V.list[0].level !== 'vision') el.append(h('p', { class: 'gr-vision' }, h('small', { text: 'Where it all goes' }), h('span', { text: V.vision[0].title })));
  const grid = h('div', { class: 'gr-grid' + (V.list.length > 1 ? ' gr-wide' : '') }), shown = new Map(); V.list.slice(0, 1).forEach((g) => grid.append(card(api, g, V.X, shown, true)));
  const rest = h('div', { class: 'gr-rest' }), more = V.list.slice(1); more.slice(0, 8).forEach((g) => rest.append(card(api, g, V.X, shown)));
  if (more.length > 8) rest.append(h('details', { class: 'gr-fold' }, h('summary', {}, h('b', { text: `${more.length - 8} more goals` }), ui.ico('chev-d', 'sm')), h('div', { class: 'gr-rest' }, more.slice(8).map((g) => card(api, g, V.X, shown)))));
  rest.append(h('div', { class: 'wc-btns' }, ui.wcBtn('New goal', () => newGoal(api), 'soft', 'plus'))); grid.append(rest); el.append(grid);
  const cal = K.calendar(V.list, V.X, C); if (cal) el.append(calPanel(api, cal, V.X.day));
}
/** every date on one calendar: where the busy months are */
function calPanel(api, cal, T) {
  const { ui, C } = api, h = ui.h, p = ui.wcPanel({ icon: 'calendar', title: 'All dates on one calendar' }), every = Math.ceil(cal.months.length / 7);
  const grid = () => cal.months.slice(1).map((m) => h('i', { class: 'm', style: `left:${m.at}%` }));
  p.append(h('div', { class: 'gr-cal' }, h('div', { class: 'ax', 'aria-hidden': 'true' }, cal.months.map((m, i) => (i % every ? null : h('span', { style: `left:${m.at}%`, text: MON3(C, m.day) })))),
    cal.rows.map((r) => h('button', { type: 'button', onclick: () => api.go('x/goals/' + r.g.id), 'aria-label': `${r.g.title}, by ${C.dayShort(r.g.deadline)}` }, h('span', { class: 'n' }, h('b', { text: r.g.title }), h('small', { text: K.dayMd(r.g.deadline, T, C) })), h('span', { class: 'tr' }, grid(), h('i', { class: 'bar' + (r.open ? ' open' : ''), style: `left:${cal.today}%;width:${Math.max(1, r.to - cal.today)}%` }), r.stops.map((s) => h('i', { class: 'stop' + (s.done ? ' on' : ''), style: `left:${s.at}%` })), h('i', { class: 'now', style: `left:${cal.today}%` }))))));
  return p;
}
function finish(api, g) { const { ui, C } = api, x = ui.A.st.goals.find((q) => q.id === g.id); if (!x) return; x.done = true; const w = C.normWin({ text: x.title, kind: 'milestone', day: api.now().day }); if (w) ui.A.st.wins.push(w); ui.commit('Goal reached. It is in your wins'); }
function newGoal(api) { const A = api.ui.A; if (typeof A.openGoal === 'function') A.openGoal(null, { level: 'quarter' }); else api.go('goals'); }

/* ------------------------------------------------------------------ one goal: its page */
function detail(el, api, g) {
  const { ui, C } = api, h = ui.h, V = look(api), X = V.X, R = K.road(g, X, C), m = R.m, p = K.pace(R), n = K.needed(R), fc = K.forecast(g, R, X, C), A = ui.A;
  const up = C.goalChain(X.goals, g)[0];
  const top = h('section', { class: 'wc-panel gr-top', 'aria-label': g.title },
    h('div', { class: 'gr-ttl' }, h('div', {}, up ? h('small', { text: `For: ${up.title}` }) : null, h('h2', { text: g.title }), g.why ? h('p', { class: 'wc-meta', text: C.clip(g.why, 160) }) : null), chip(ui, g.done ? { word: 'Done', tone: 'green' } : p)),
    scene(api, g, R, true));
  const there = !g.done && R.pct != null && R.pct >= 100, step = g.done ? null : there ? h('div', { class: 'gr-stick' }, h('div', { class: 'gr-next wc-row big' }, h('span', { class: 'gr-dot', 'aria-hidden': 'true' }, ui.ico('trophy')), h('div', { class: 'tx' }, h('small', { text: 'You are there' }), h('b', { text: 'Everything counted is done' })), ui.wcBtn('Finish it', () => finish(api, g), 'sm'))) : h('div', { class: 'gr-stick' }, stepRow(api, g, X, true));

  /* how it stands */
  const num = ui.wcPanel({ icon: 'trend', title: 'Pace and forecast' });
  num.append(h('div', { class: 'gr-now' }, h('b', { text: m.cur == null ? (m.pct == null ? 'Not known' : m.pct + '%') : m.unit === '%' ? `${Math.round(m.cur)}%` : m.usd ? K.usd(m.cur) : String(m.cur) }), m.cur != null && m.goal && m.unit !== '%' ? h('span', { text: `of ${K.amount(m, m.goal)}` }) : null, m.hand ? ui.wcBtn('Update', () => askNumber(api, g), 'soft sm') : null));
  if (m.per === 'month' && m.months) num.append(bars(api, m));
  const rows = [];
  if (m.pct == null) rows.push(['info', m.text + '.', 'Tasks, milestones or a real number make the road move.']);
  else if (m.from) rows.push(['link', `Counts ${m.from}.`, m.per === 'month' ? m.text : '']);
  if (p && m.pct != null) rows.push(['clock', p.text, n ? n.text + '.' : '']);
  if (m.bots) rows.push(['info', 'Trading money is shown here, never pushed: no pace and no forecast.', '']);
  if (fc) rows.push(['flag', fc.ok ? `Lands ${fc.from === fc.to ? 'about' : 'between'} ${fc.text.replace(' to ', ' and ')}${fc.verdict ? ', ' + fc.verdict : ''}.` : fc.why, fc.ok ? fc.why : '', fc.tone]);
  num.append(h('ul', { class: 'gr-facts' }, rows.map(([ic, a, b, tone]) => h('li', { class: tone || '' }, ui.ico(ic, 'sm'), h('span', {}, h('b', { text: a }), b ? h('small', { text: b }) : null)))));
  const wi = g.done ? null : K.whatIf(R, X, C); if (wi) num.append(ifRow(api, g, m, wi, X));
  const L = (linksOf(api).get().links || {})[g.id], linked = L && g.metric === 'number';
  if (linked && m.cur != null && m.cur !== g.cur) num.append(h('div', { class: 'gr-sync' }, h('span', { text: `The rest of the planner still shows ${K.usd(g.cur || 0)}.` }), ui.wcBtn('Bring it up to date', () => { g.cur = m.cur; ui.commit('Goal brought up to date'); }, 'soft sm')));
  num.append(h('div', { class: 'plx-btns' }, ui.wcBtn(m.cur == null || m.pct == null ? 'Follow a real number' : 'Change what counts', () => askLink(api, g), m.pct == null ? '' : 'ghost sm'), m.need === 'money' ? h('a', { class: 'wc-btn soft sm', href: 'money.html' }, 'Open Money') : null));

  /* the months, the weeks, today */
  const plan = ui.wcPanel({ icon: 'bullseye', title: 'From today to the finish' }), LD = K.ladder(g, X, C, R), ol = h('ol', { class: 'gr-ladder' });
  const rung = (r) => { const li = h('li', { class: 'gr-rung' + (r.key === 'today' ? ' now' : '') + (r.end ? ' end' : '') + (r.items.length ? '' : ' bare') }, h('div', { class: 'gr-rh' }, h('b', { text: r.title }), r.sub ? h('span', { text: r.sub }) : null, r.mark != null && r.mark > (m.cur || 0) ? h('span', { class: 'mk', text: `stand at ${K.amount(m, r.mark)}` }) : null)); if (r.end) li.append(h('p', { class: 'gr-fin', text: r.text })); if (r.items.length) li.append(h('ul', { class: 'wc-list' }, r.items.slice(0, 6).map((x) => item(api, x)), r.items.length > 6 ? h('li', { class: 'gr-plus' }, h('details', { class: 'gr-fold' }, h('summary', {}, h('b', { text: `${r.items.length - 6} more` }), ui.ico('chev-d', 'sm')), h('ul', { class: 'wc-list' }, r.items.slice(6, 60).map((x) => item(api, x))))) : null)); else if (r.key === 'today' && !g.done) li.append(h('p', { class: 'wc-meta', text: 'Nothing for this goal today.' })); return li; };
  const months = LD.filter((r) => /^\d/.test(r.key) && (r.items.length || !R.end || r.key !== R.end.slice(0, 7))), rest = quiet(months, C, m), near = rest.slice(0, 5), far = rest.slice(5);
  LD.filter((r) => r.key === 'today' || r.key === 'week').forEach((r) => { if (r.key === 'today' || r.items.length || r.mark > (m.cur || 0)) ol.append(rung(r)); });
  near.forEach((r) => ol.append(rung(r)));
  if (far.length) { const d = h('details', { class: 'gr-fold', open: open.has(g.id) || null }, h('summary', {}, h('b', { text: `${far.length} later ${far.length === 1 ? 'part' : 'parts'}` }), ui.ico('chev-d', 'sm')), h('ol', { class: 'gr-ladder in' }, far.map(rung))); d.addEventListener('toggle', () => (d.open ? open.add(g.id) : open.delete(g.id))); ol.append(h('li', { class: 'gr-rung bare' }, d)); }
  LD.filter((r) => r.key === 'open' || r.key === 'end').forEach((r) => ol.append(rung(r)));
  plan.append(ol); const CUT = K.cut(g, X, C, R);
  plan.append(h('div', { class: 'plx-btns' }, !g.deadline ? ui.wcBtn('Set the date', () => askDate(api, g), 'sm', 'calendar') : CUT.length && !g.milestones.some((x) => x.due) ? ui.wcBtn('Cut it into months', () => askCut(api, g, CUT), 'sm', 'layers') : null, ui.wcBtn('Add a step', () => askStep(api, g), 'soft sm', 'plus'), weekOf(api, g, X, R), typeof A.openGoal === 'function' ? ui.wcBtn('Edit the goal', () => A.openGoal(g.id), 'ghost sm') : null));
  el.append(h('div', { class: 'gr-two gr-wide' }, h('div', { class: 'gr-col' }, top, step, num), h('div', { class: 'gr-col' }, plan)));
}
const open = new Set();
/** months without anything to do or to reach in a row become one line */
function quiet(months, C, m) {
  const out = []; for (const r of months) { const bare = !r.items.length && (r.mark == null || r.mark <= (m.cur || 0) || (out.length && out[out.length - 1].mark === r.mark)), last = out[out.length - 1]; if (bare && last && last.bare) { last.to = r; last.title = `${last.first.title} to ${r.title}`; } else out.push(bare ? { ...r, mark: null, bare: true, first: r, sub: 'nothing set' } : r); } return out;
}
function item(api, x) {
  const { ui, C } = api, h = ui.h, T = api.now().day, A = ui.A, sub = [x.kind === 'goal' ? (C.LEVELS.find((l) => l[0] === x.level) || [, ''])[1] + ' goal' : x.kind === 'pm' ? x.of : x.kind === 'milestone' ? 'Milestone' : x.wait ? 'Waiting' : '', x.day && x.day !== T ? (x.late ? 'was due ' : '') + K.dayMd(x.day, T, C) : x.late ? 'late' : ''].filter(Boolean).join(' · ');
  const go = x.kind === 'task' ? () => ui.openTask(x.id) : x.kind === 'goal' ? () => api.go('x/goals/' + x.id) : x.kind === 'pm' && typeof A.openProject === 'function' ? () => A.openProject(x.id) : null, words = [h('span', { class: 't', text: x.text }), sub ? h('span', { class: 'wc-meta' + (x.late ? ' late' : ''), text: sub }) : null];
  return h('li', { class: 'wc-row' + (x.done ? ' done' : '') }, x.kind === 'task' ? ui.wcCheck(x.done, (x.done ? 'Not done: ' : 'Done: ') + x.text, () => ui.toggleDone(x.id)) : x.kind === 'milestone' ? ui.wcCheck(x.done, (x.done ? 'Not done: ' : 'Done: ') + x.text, () => tickStone(api, x.goal, x.id)) : h('span', { class: 'gr-dot', 'aria-hidden': 'true' }, ui.ico(x.kind === 'goal' ? 'target' : 'folder')), go ? h('button', { type: 'button', class: 'main', onclick: go }, words) : h('div', { class: 'main' }, words));
}
const tried = new Map();   // where he left the slider, for this visit
function ifRow(api, g, m, wi, X) {
  const { ui, C } = api, h = ui.h, out = h('b'), day = h('span'), old = tried.get(g.id), v0 = old && old >= wi.min && old <= wi.max ? old : wi.start;
  const r = h('input', { type: 'range', min: wi.min, max: wi.max, step: wi.step, value: v0, 'aria-label': 'What if: how much a week' });
  const say = () => { const v = Number(r.value), L = wi.land(v), k = v % 1 === 0 ? 1 : (v * 2) % 1 === 0 ? 2 : (v * 4) % 1 === 0 ? 4 : 8; out.textContent = m.usd ? `${K.usd(v)} a week` : m.unit === '%' ? `${v}% a week` : `${K.amount(m, v * k)} ${k === 1 ? 'a week' : `every ${k} weeks`}`; day.textContent = K.dayMd(L.day, X.day, C); day.className = L.ok ? 'ok' : 'late'; r.setAttribute('aria-valuetext', `${out.textContent}: there by ${C.dayShort(L.day)}`); };
  r.addEventListener('input', () => { tried.set(g.id, Number(r.value)); say(); }); say();
  return h('div', { class: 'gr-if' }, h('small', { text: 'What if' }), h('div', {}, out, h('span', { class: 'to', text: 'there by' }), day), r);
}
/** income by month with the line it must reach */
function bars(api, m) {
  const { ui, C } = api, h = ui.h, top = Math.max(m.goal, ...m.months.map((x) => x.usd));
  return h('div', { class: 'gr-bars', role: 'img', 'aria-label': m.months.map((x) => `${C.MON[Number(x.ym.slice(5)) - 1]} ${x.n ? K.usd(x.usd) : 'nothing entered'}`).join(', ') }, h('i', { class: 'goal', style: `bottom:${Math.round((m.goal / top) * 84) + 24}px` }, h('span', { text: K.usd(m.goal) })), m.months.map((x, i) => h('span', { class: 'b' + (i === m.months.length - 1 ? ' cur' : '') }, h('i', { style: `height:${x.n ? Math.max(3, Math.round((x.usd / top) * 84)) : 0}px` }), h('small', { text: C.MON[Number(x.ym.slice(5)) - 1] }))));
}

/* ------------------------------------------------------------------ the sheets: nothing is saved before he taps */
function weekOf(api, g, X, R) {   // this week's share of the goal as a weekly goal under it
  const { ui, C } = api, ws = C.weekStart(X.day), we = C.addDays(ws, 6); if (g.done || C.LEVELS.findIndex((l) => l[0] === g.level) > 3 || C.weekGoals(X.goals, ws).some((x) => K.family(g, X).ids.has(x.id))) return null;
  return ui.wcBtn('Goal for this week', () => api.sheet({ title: 'This week', build: (b, close) => {
    const inp = ui.h('input', { type: 'text', maxlength: '120', placeholder: 'e.g. three proposals out', 'aria-label': 'Goal for this week' }), n = K.needed(R); b.append(ui.h('p', { class: 'lead', text: `What moves "${g.title}" by ${C.dayShort(we)}?${n ? ' ' + n.text + '.' : ''}` }), ui.field('Goal for this week', inp),
      ui.h('div', { class: 'sh-foot' }, ui.wcBtn('Add it to this week', () => { const q = C.normGoal({ title: inp.value, level: 'week', parent: g.id, deadline: we, created: X.day, dept: g.dept }); if (!q) { inp.focus(); return; } ui.A.st.goals.push(q); close(); ui.commit('Weekly goal added'); }))); setTimeout(() => inp.focus(), 60);
  } }), 'soft sm');
}
function askDate(api, g) {
  const { ui, C } = api, T = api.now().day;
  api.sheet({ title: 'When should it be done?', build: (b, close) => {
    const d = ui.h('input', { type: 'date', min: T, value: g.deadline, 'aria-label': 'Date' }), quick = [['One month', C.addMonths(T, 1)], ['Three months', C.addMonths(T, 3)], ['Six months', C.addMonths(T, 6)], ['One year', C.addMonths(T, 12)]];
    b.append(ui.h('div', { class: 'wc-btns' }, quick.map(([l, v]) => ui.wcBtn(l, () => { d.value = v; }, 'soft sm'))), ui.field('Date', d), ui.h('div', { class: 'sh-foot' }, ui.wcBtn('Set the date', () => { const x = ui.A.st.goals.find((q) => q.id === g.id); if (!x || !C.validDay(d.value)) { d.focus(); return; } x.deadline = d.value; close(); ui.commit('Date set'); })));
  } });
}
function askNumber(api, g) {
  const { ui } = api, h = ui.h, pc = g.metric === 'manual', now = pc ? g.pct : g.cur || 0;
  api.sheet({ title: 'Where are you now?', build: (b, close) => {
    const i = h('input', { type: 'text', inputmode: 'decimal', value: String(now), 'aria-label': 'The number now', class: 'gr-num' }), val = () => Number(String(i.value).replace(/[$,%\s]/g, '')), st = (n) => () => { i.value = String(Math.max(0, Math.round(((val() || 0) + n) * 100) / 100)); };
    b.append(h('p', { class: 'lead', text: g.title }), h('div', { class: 'gr-stepper' }, ui.wcBtn('−', st(pc ? -5 : -1), 'soft', null, { 'aria-label': 'Less' }), i, ui.wcBtn('+', st(pc ? 5 : 1), 'soft', null, { 'aria-label': 'More' })), h('p', { class: 'wc-meta', text: pc ? 'Percent done' : `of ${(g.goal || 0).toLocaleString('en-US')} ${g.unit}` }),
      h('div', { class: 'sh-foot' }, ui.wcBtn('Save', () => { const v = val(), x = ui.A.st.goals.find((q) => q.id === g.id); if (!x || !Number.isFinite(v) || v < 0) { i.focus(); return; } if (pc) x.pct = Math.min(100, Math.round(v)); else x.cur = v; close(); ui.commit('Number updated'); })));
  } });
}
function askCut(api, g, rows) {
  const { ui, C } = api, h = ui.h, T = api.now().day;
  api.sheet({ title: 'Cut it into months', build: (b, close) => {
    const F2 = rows.map((r) => ({ r, i: h('input', { type: 'text', maxlength: '120', value: r.text, placeholder: 'What must be true by then?', 'aria-label': 'By ' + C.dayShort(r.day) }) }));
    b.append(h('p', { class: 'lead', text: rows.some((r) => r.text) ? 'An even split from where you are today. Change what you like; an empty line is left out.' : 'One line for each month: what must be true by then? An empty line is left out.' }), h('div', { class: 'gr-cut' }, F2.map(({ r, i }) => ui.field('By ' + K.dayMd(r.day, T, C), i))),
      h('div', { class: 'sh-foot' }, ui.wcBtn('Add these milestones', () => { const x = ui.A.st.goals.find((q) => q.id === g.id), L = F2.map(({ r, i }) => ({ text: C.clip(i.value, 120), day: r.day })).filter((q) => q.text); if (!x || !L.length) { F2[0].i.focus(); return; } const room = 30 - x.milestones.length; L.slice(0, room).forEach((q) => x.milestones.push({ id: C.newId('m'), text: q.text, due: q.day, done: false })); close(); ui.commit(`${Math.min(room, L.length)} milestone${Math.min(room, L.length) === 1 ? '' : 's'} on the road`); })));
  } });
}
/** what counts for this goal: a real number on this phone, or one he keeps himself */
function askLink(api, g) {
  const { ui, C } = api, h = ui.h, X = ctx(api), A = ui.A, box = linksOf(api), old = X.links[g.id] || null, guess = K.readTarget(g.target) || K.readTarget(g.title) || {}, goal0 = g.goal || (old && old.goal) || guess.n || '';
  let per = (old && old.per) || guess.per || 'total', pick = '';
  api.sheet({ title: 'What counts for it?', build: (b, close) => {
    const target = h('input', { type: 'text', inputmode: 'decimal', value: goal0 === '' ? '' : Number(goal0).toLocaleString('en-US'), placeholder: 'e.g. 3,000', 'aria-label': 'Target' }), unit = h('input', { type: 'text', maxlength: '16', value: g.metric === 'number' ? g.unit : guess.usd ? '$' : guess.unit || '', placeholder: '$, clients, pages', 'aria-label': 'What is counted' });
    const out = h('div', { class: 'gr-links', role: 'radiogroup', 'aria-label': 'What counts for it' }), more = h('div', { class: 'gr-lmore' }), save = ui.wcBtn('Follow it', go), opts = [];
    const add = (id, t, s, dim) => opts.push({ id, t, s, dim });
    for (const [k, l] of K.INCOME) { const R = K.incomeRows(X.money, k); if (k === 'all' || R.length) add('income:' + k, l, R.length ? `${K.usd(R.reduce((a, r) => a + r.usd, 0))} in ${R.length} ${R.length === 1 ? 'entry' : 'entries'}` : 'Nothing entered in Money yet: the road waits for the first entry', !R.length); }
    for (const f of X.fin) add('fin:' + f.id, `Savings: ${f.label}`, `${K.usd(f.saved || 0)} of ${K.usd(f.target)}, from Money`);
    if (X.paid != null) add('payouts', 'Real payouts received', `${K.usd(X.paid)} so far`);
    for (const k of ['lit', 'atlas']) { const a = X.accts[k], M = C.METRICS.find((m) => m[0] === 'acct:' + k); if (a && a.profit != null && a.goal && M) add('acct:' + k, M[1], `${K.usd(Math.max(0, a.profit))} of ${K.usd(a.goal)}, simulated, from the PC report`); }
    add('number', 'A number I keep myself', 'You type it in when it changes'); add('auto', 'Tasks and milestones', 'Moves when you tick them');
    pick = old ? 'income:' + old.src : g.metric === 'money' ? 'fin:' + g.fin : g.metric === 'number' ? 'number' : opts.some((o) => o.id === g.metric) ? g.metric : guess.usd ? (X.fin.length ? 'fin:' + X.fin[0].id : 'income:all') : guess.n ? 'number' : 'auto';
    if (!opts.some((o) => o.id === pick)) pick = 'number';
    const paint = () => { ui.clear(out).append(...opts.map((o) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(o.id === pick), class: 'gr-opt' + (o.dim ? ' dim' : ''), onclick: () => { pick = o.id; paint(); } }, h('i', { 'aria-hidden': 'true' }), h('span', {}, h('b', { text: o.t }), h('small', { text: o.s })))));
      const inc = pick.startsWith('income:'); ui.clear(more).append(...[inc ? ui.wcTabs([['total', 'All together'], ['month', 'In one month']], per, (v) => { per = v; paint(); }, 'Counted how') : null, /^(income|payouts|number)/.test(pick) ? ui.field(inc || pick === 'payouts' ? 'Target $' : 'Target', target) : null, pick === 'number' ? ui.field('What is counted', unit) : null].filter(Boolean)); };
    function go() {
      const x = A.st.goals.find((q) => q.id === g.id); if (!x) return; const v = Number(target.value.replace(/[$,\s]/g, '')), need = /^(income|payouts|number)/.test(pick); if (need && !(v > 0)) { target.focus(); api.toast('Set the target first'); return; }
      const L = { ...(box.get().links || {}) }; delete L[g.id]; let ok = true;
      if (pick.startsWith('income:')) { L[g.id] = { k: 'income', src: pick.slice(7), per, goal: v, from: per === 'total' ? (old && old.from) || x.created || X.day : '' }; ok = box.set((s) => ({ ...s, links: L })); if (!ok) return api.toast('The phone could not keep it: storage is full'); x.metric = 'number'; x.unit = '$'; x.goal = v; const m = K.measure(x, { ...X, links: L }, C); if (m.cur != null) x.cur = m.cur; }
      else { if (pick === 'number') { x.metric = 'number'; x.goal = v; x.unit = C.clip(unit.value, 16); if (x.cur == null) x.cur = 0; } else if (pick.startsWith('fin:')) { x.metric = 'money'; x.fin = pick.slice(4); } else { x.metric = pick; if (pick === 'payouts') x.goal = v; } box.set((s) => ({ ...s, links: L })); }
      close(); ui.commit('The road follows it now');
    }
    paint(); b.append(h('p', { class: 'lead', text: 'The road moves with this number. It is read on this phone and stays here.' }), out, more, h('div', { class: 'sh-foot' }, save));
  } });
}

/* ------------------------------------------------------------------ the page: drawn again when his plan changed, never while he types */
const sig = (api) => { const A = api.ui.A; let m = ''; try { m = String((localStorage.getItem(F.KEY) || '').length); } catch (e) { /* private mode */ } return [A.st.updated, A.tasks.length, A.paid, !!A.M, api.now().day, m, JSON.stringify(linksOf(api).get().links || {}).length].join('|'); };
function drawPage(el, api) {
  const ui = api.ui, id = api.path.split('/')[0], g = id && ui.A.st.goals.find((x) => x.id === id), f = document.activeElement && document.activeElement.dataset && el.contains(document.activeElement) ? document.activeElement.dataset.f : '', y = scrollY;
  const box = ui.h('div', { class: 'plx-goals' });
  if (g) { box.append(ui.h('div', { class: 'gr-nav' }, ui.h('button', { type: 'button', class: 'wc-btn ghost sm', onclick: () => api.go('x/goals') }, ui.ico('chev-l', 'sm'), 'All roads'))); detail(box, api, g); }
  else { if (id) box.append(ui.h('p', { class: 'plx-lead', text: 'That goal is not on this phone any more.' })); overview(box, api); }
  el.replaceChildren(box); if (y) scrollTo({ top: y, behavior: 'instant' }); if (f) { const t = el.querySelector(`[data-f="${CSS.escape(f)}"]`); if (t) t.focus({ preventScroll: true }); }
}

export default {
  id: 'goals', title: 'Goal roads', line: 'What to do today to reach each goal', slots: ['goals-top'], order: 20, fold: true,
  mount(el, api) { this.update(api); },
  /** opened on the Goals page: the main road from the side and its next step; the rest is one tap away */
  update(api) {
    const el = api.el, { ui, C } = api, h = ui.h, V = look(api), g = V.list[0], fold = el.querySelector(':scope > .plx-up'), box = h('section', { class: 'wc-panel plx-goals gr-mini' });
    if (!g) box.append(h('p', { class: 'plx-lead', text: 'Write one goal and a date: it becomes a road with a next step.' }), h('div', { class: 'plx-btns' }, ui.wcBtn('Write a goal', () => newGoal(api), 'sm', 'plus')));
    else { const R = K.road(g, V.X, C); box.append(h('button', { type: 'button', class: 'gr-head', onclick: () => api.go('x/goals/' + g.id) }, h('span', { class: 'tt' }, h('b', { text: g.title }), h('span', { class: 'wc-meta', text: R.m.text })), chip(ui, K.pace(R)), ui.ico('chev-r', 'sm')), lane(api, R, g.title), stepRow(api, g, V.X), V.list.length > 1 ? h('button', { type: 'button', class: 'wc-more', onclick: () => api.go('x/goals') }, `All ${V.list.length} roads`) : null); }
    [...el.children].forEach((c) => { if (c !== fold) c.remove(); }); el.prepend(box);
  },
  unmount() {},
  /** the folded tile: the next step of the main goal */
  glance(api) { const V = look(api); if (!V.list.length) return 'No goal yet'; const S = V.list.map((g) => K.nextStep(g, V.X, api.C)), s = S.find((q) => q.kind !== 'none') || S[0], t = s.kind === 'none' ? 'Write the next step' : 'Next: ' + s.text; return t.length > 24 ? t.slice(0, 23).trimEnd() + '…' : t; },
  page(el, api) { drawPage(el, api); let was = sig(api); const again = () => { const s = sig(api); if (s === was || document.hidden) return; const a = document.activeElement; if (a && el.contains(a) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return; was = s; drawPage(el, api); }; api.every(400, again); api.bus.on('show', again); },
};
