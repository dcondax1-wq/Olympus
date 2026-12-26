/* PLAN MY DAY / PLAN MY WEEK (p-auto 2026-12-26): the page at #x/auto and one line on Today and Week. The engine is auto-core.js (pure).
 * Nothing on his lists changes until he presses "Use this plan": one step, one Undo. Everything stays on this phone. Text only (textContent). */
import make, { RULES, normRules, hint } from './auto-core.js?v=1';

let K = null, api = null, root = null, shown = null;
if (typeof document !== 'undefined' && !document.querySelector('link[data-plx-auto]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./auto.css?v=1', import.meta.url).href; l.dataset.plxAuto = ''; document.head.appendChild(l); }
const S = { mode: 'day', day: '', draft: {}, what: null };
const EMPTY = { rules: { ...RULES }, last: null };

/* ------------------------------------------------------------------ what the engine reads */
const store = () => api.store('auto', EMPTY);
const clock = () => { const n = api.now ? api.now() : null; return n && n.day ? n : { ms: Date.now(), ...api.C.nowOf(new Date()) }; };
/** his Google events, the same one-hour cache the calendar shows (titles and times, this phone only); off when he switched that calendar off */
function google(days) {
  const out = {}, A = api.ui.A; if (A.st.prefs.calsOff.includes('google')) return out;
  try {
    const j = JSON.parse(localStorage.getItem('ren.personal.google.events') || 'null'); if (!j || !Array.isArray(j.events) || typeof j.at !== 'number' || Date.now() - j.at > 36e5 || j.at > Date.now() + 6e4) return out;
    for (const e of j.events.slice(0, 600)) {
      if (!e || e.ad || typeof e.t !== 'string') continue; const s = new Date(e.s), f = new Date(e.e); if (isNaN(s) || isNaN(f) || f <= s) continue;
      const a = api.C.nowOf(s), b = api.C.nowOf(f);
      for (const d of days) if (a.day <= d && b.day >= d) (out[d] = out[d] || []).push({ s: a.day === d ? a.min : 0, e: b.day === d ? b.min : 1440, title: e.t.slice(0, 120), kind: 'google' });
    }
  } catch (e) { /* no Google events on this phone */ }
  return out;
}
function ctx(over) {
  const A = api.ui.A, T = clock(), g = []; for (let k = 0; k < 15; k++) { g.push(api.C.addDays(T.day, k)); if (S.day) g.push(api.C.addDays(S.day, k)); }
  return { st: A.st, tasks: A.tasks, today: T.day, nowMin: T.min, rules: normRules((store().get() || {}).rules), extra: google([...new Set(g)]), draft: S.draft, what: S.what, ...(over || {}) };
}
const touched = () => Object.keys(S.draft).some((k) => (k === 'redo' ? S.draft.redo : S.draft[k] && Object.keys(S.draft[k]).length));
const planOf = (c) => (S.mode === 'week' ? K.planWeek(c, S.day, 7) : K.planDay(c, S.day));
const stayOf = (p) => new Map(p.kept.filter((b) => b.id).concat(p.blocks).map((b) => [b.id, { day: b.day, s: b.s }]));
const task = (id) => api.ui.A.tasks.find((t) => t.id === id) || { text: 'A task', id };
const nice = (d) => { const w = api.C.dayWord(d, clock().day); return /^(Today|Tomorrow)$/.test(w) ? w : `${api.C.WDL[api.C.dow(d)]} ${Number(d.slice(8))}`; };

/* ------------------------------------------------------------------ the one line on Today and Week */
const lines = new Map();   // slot -> { sig, l }: worked out again only when his entries, the minute or the day changed
function lineFor(slot) {
  const { C } = api, A = api.ui.A, T = clock(), day = C.validDay(A.day || '') ? A.day : T.day, ws = C.weekStart(day);
  try { return (slot || '').startsWith('week') ? (C.addDays(ws, 6) >= T.day ? K.line(ctx({ draft: {}, what: null, start: ws > T.day ? ws : T.day }), slot) : null) : day === T.day ? K.line(ctx({ draft: {}, what: null }), 'today-mid') : null; } catch (e) { console.warn('Plan: no line', e); return null; }
}
function drawLine(el, slot) {
  const { ui, C } = api, A = ui.A, T = clock(), day = C.validDay(A.day || '') ? A.day : T.day, sig = [A.savedAt, A.tasks.length, T.day, T.min, day, JSON.stringify((store().get() || {}).rules)].join('|');
  let c = lines.get(slot); if (c && c.sig === sig && c.el === el) return;
  const l = lineFor(slot);
  lines.set(slot, { sig, el }); ui.clear(el); if (!l) return;
  el.appendChild(ui.h('div', { class: 'plx-auto' }, ui.h('div', { class: 'au-line' + (l.tone ? ' ' + l.tone : '') }, ui.h('p', {}, ui.h('b', { text: l.t }), ui.h('span', { text: l.sub })),
    ui.wcBtn(l.act, () => open(l.week ? 'week' : 'day', l.day), 'soft sm', null, { 'aria-label': `${l.act}: ${l.t}` }))));
}
/** opens the page on a day or a week; a fresh start, nothing carried over */
function open(mode, day) { S.mode = mode; S.day = day; S.draft = {}; S.what = null; api.go(`x/auto/${mode === 'week' ? 'week' : day}`); S.day = day; }

/* ------------------------------------------------------------------ the page */
const pos = (m, a, b) => `${Math.max(0, Math.min(100, ((m - a) / (b - a)) * 100)).toFixed(2)}%`;
/** a day drawn as one bar: what is fixed, what this plan adds, what stays free; his clock */
function strip(F, blocks, big) {
  const { h } = api.ui, { C } = api, W = C.dayWindow(api.ui.A.st.prefs), a = Math.floor(Math.min(W.wake, F.from) / 60) * 60, b = Math.max(Math.ceil(W.sleep / 60) * 60, a + 240), T = clock();
  const seg = (s, e, cls) => { const x = Math.max(a, s), y = Math.min(b, e); return y > x ? h('i', { class: cls, style: `left:${pos(x, a, b)};width:calc(${pos(y, a, b)} - ${pos(x, a, b)})` }) : null; };
  const bar = h('div', { class: 'au-bar' + (big ? ' big' : ''), 'aria-hidden': 'true' }, F.busy.filter((x) => x.kind !== 'sleep').map((x) => seg(x.s, x.e, x.kind === 'kept' || x.kind === 'timed' ? 'k' : 'f')), blocks.map((x) => seg(x.s, x.e, 'p')), F.day === T.day && T.min > a ? h('u', { style: `left:${pos(T.min, a, b)}` }) : null);
  if (!big) return bar;
  const step = (b - a) / 60 > 13 ? 240 : 180, ticks = []; for (let m = Math.ceil(a / step) * step; m <= b - 30; m += step) if (m >= a + 20) ticks.push(h('span', { style: `left:${pos(m, a, b)}`, text: m === 720 ? 'Noon' : C.fmtTime(C.toHm(m)).replace(':00', '') }));
  return h('div', { class: 'au-strip' }, bar, h('div', { class: 'au-ticks', 'aria-hidden': 'true' }, ticks));
}
function setDraft(k, id, v) { const o = { ...(S.draft[k] || {}) }; if (v == null) delete o[id]; else o[id] = v; S.draft = { ...S.draft, [k]: o }; paint(true); }
function clearOf(id) { const D = {}; for (const k of Object.keys(S.draft)) { if (k === 'redo') { D.redo = S.draft.redo; continue; } const o = { ...S.draft[k] }; delete o[id]; D[k] = o; } S.draft = D; }

/** the length and the reason that counts; a second one only when both are short (all of them are in its sheet) */
const brief = (len, why, week) => { const x = [len], a = why[0], c = why.slice(1).find((w) => !/^No gap/.test(w)); if (a) x.push(a); if (!week && c && (a + c).length <= 34) x.push(c); return x.join('\u00a0· '); };
function row(b, moved, week) {
  const { h } = api.ui, t = task(b.id), len = b.len.src === 'yours' || b.len.src === 'set' ? K.span(b.e - b.s) : b.len.say;
  return h('button', { type: 'button', class: 'au-row p' + (b.late ? ' late' : ''), 'data-id': b.id, onclick: () => edit(b), 'aria-label': `${t.text}, ${K.tm(b.s)} to ${K.tm(b.e)}. ${b.why.join('. ')}. Change it` },
    h('span', { class: 'tm' }, K.tm(b.s)), h('span', { class: 'tx' }, h('b', { text: t.text }), moved ? h('em', { text: moved }) : null, h('small', { text: brief(len, b.why, week) })));
}
function timeline(p, F, cmp) {
  const { h } = api.ui, T = clock(), isT = F.day === T.day, list = [];
  for (const b of F.busy) if (b.kind !== 'sleep' && b.e > (isT ? T.min : 0)) list.push({ s: b.s, e: b.e, b, fix: true });
  for (const b of p.blocks) if (b.day === F.day) list.push({ s: b.s, e: b.e, b });
  list.sort((x, y) => x.s - y.s || (x.fix ? -1 : 1));
  const out = []; let cur = F.from; const was = new Map((cmp ? cmp.moved : []).map((m) => [m.id, m.from])), fresh = new Set(cmp ? cmp.fresh : []);
  const gap = (a, b) => { if (b - a >= 30) out.push(h('p', { class: 'au-gap' }, `${K.span(b - a)} free`)); };
  for (const x of list) {
    gap(cur, Math.min(x.s, F.to)); cur = Math.max(cur, x.e);
    if (!x.fix) { const w = was.get(x.b.id); out.push(row(x.b, w ? `was ${w.day !== F.day ? api.C.WD[api.C.dow(w.day)] + ' ' : ''}${K.tm(w.s)}` : fresh.has(x.b.id) ? 'new in this version' : '')); continue; }
    const kept = x.b.kind === 'kept' || x.b.kind === 'timed';
    out.push(h('div', { class: 'au-row fx' + (kept ? ' k' : '') }, h('span', { class: 'tm' }, K.tm(x.s)), h('span', { class: 'tx' }, h('b', { text: x.b.title }), h('small', { text: `to ${K.tm(x.e)}${x.b.over ? ', 1 h over' : x.b.kind === 'kept' ? ', already planned' : x.b.kind === 'timed' ? ', your set time' : x.b.go ? `, ${x.b.go} min to get there` : ''}` }))));
  }
  gap(cur, F.to);
  return out;
}

/** one task of the plan: length, time, day, or leave it out. Only the draft changes */
function edit(b) {
  const { ui, C } = api, t = task(b.id), { h } = ui, T = clock();
  ui.sheet(t.text, (box) => {
    box.classList.add('plx-auto');
    const len = b.e != null && b.s != null ? b.e - b.s : b.len ? b.len.min : 30, opts = [...new Set([15, 30, 45, 60, 90, 120, len])].sort((x, y) => x - y);
    if (b.why && b.why.length) box.appendChild(h('ul', { class: 'au-why' }, b.why.map((w) => h('li', { text: w })), b.len ? h('li', { text: `Length: ${b.len.say}` }) : null, t.goal && ui.goalName && ui.goalName(t.goal) ? h('li', { text: `For your goal: ${ui.goalName(t.goal)}` }) : null));
    const done = (fn) => { ui.closeAll(); fn(); };
    box.appendChild(h('div', { class: 'au-f' }, h('h4', { text: 'How long' }), ui.wcTabs(opts.map((m) => [m, K.span(m)]), len, (m) => done(() => { setDraft('part', b.id, null); setDraft('est', b.id, Number(m)); }), 'How long')));
    if (b.s != null) {
      const inp = h('input', { type: 'time', value: C.toHm(b.s), 'aria-label': 'Start time', step: '300' });
      box.appendChild(h('div', { class: 'au-f' }, h('h4', { text: 'Start at' }), h('div', { class: 'au-two' }, inp, ui.wcBtn('Set the time', () => { const m = C.toMin(inp.value); if (m == null) return; if (b.day === T.day && m < T.min) { api.toast('That time has passed'); return; } done(() => { S.draft = { ...S.draft, at: { ...(S.draft.at || {}), [b.id]: { day: b.day, s: m } } }; paint(true); const q = shown && shown.plan.blocks.find((x) => x.id === b.id); if (!q) { setDraft('at', b.id, null); api.toast('Something is already there. Nothing changed'); } }); }, 'soft'))));
    }
    const days = []; for (let k = 0; k < 7; k++) { const d = C.addDays(T.day, k); if (d !== b.day) days.push(d); }
    box.appendChild(h('div', { class: 'au-f' }, h('h4', { text: 'Another day' }), h('div', { class: 'wc-tabs' }, days.map((d) => h('button', { type: 'button', onclick: () => done(() => { clearOf(b.id); setDraft('push', b.id, d); }) }, C.dayWord(d, T.day).replace(/ [A-Z][a-z]+ (\d+)$/, ' $1'))))));
    box.appendChild(h('div', { class: 'sh-foot' }, ui.wcBtn('Leave it out', () => done(() => { clearOf(b.id); setDraft('skip', b.id, 1); }), 'soft'), ui.openTask ? ui.wcBtn('Open the task', () => { ui.closeAll(); ui.openTask(b.id); }, 'ghost') : null));
  });
}

function outRows(p) {
  const { h, wcBtn } = api.ui; if (!p.out.length) return null;
  const n = p.out.filter((x) => !x.wait).length;
  return h('section', { class: 'au-sec au-out' }, h('h3', { text: n ? (p.week ? 'Does not fit this week' : `Does not fit ${api.C.dayWordLc(p.days[0], clock().day)}`) : 'Waiting on something' }), p.out.slice(0, 8).map((o) => h('div', { class: 'au-o' }, h('button', { type: 'button', class: 'au-ot', onclick: () => edit({ id: o.id, day: p.days[0], s: null, e: null, len: o.len, why: [o.why] }) }, h('b', { text: task(o.id).text }), h('small', { text: o.why })),
    h('div', { class: 'au-fix' }, o.day ? wcBtn(`${api.C.dayWord(o.day.day, clock().day).replace(/ [A-Z][a-z]+ (\d+)$/, ' $1')}, ${K.tm(o.day.s)}`, () => { clearOf(o.id); setDraft('push', o.id, o.day.day); }, 'soft sm') : null, o.short ? wcBtn(`Do ${K.span(o.short)} of it`, () => setDraft('part', o.id, o.short), 'soft sm') : null))),
    p.out.length > 8 ? h('p', { class: 'au-note', text: `And ${p.out.length - 8} more.` }) : null,
    !p.week && p.out.filter((o) => o.day).length > 1 ? wcBtn('Move all of them', () => { const push = { ...(S.draft.push || {}) }; for (const o of p.out) if (o.day) push[o.id] = o.day.day; S.draft = { ...S.draft, push }; paint(true); }, 'ghost') : null);
}
function pushedRows(p) {
  const { h, wcBtn } = api.ui; if (!p.pushed.length) return null;
  return h('section', { class: 'au-sec' }, h('h3', { text: 'Moves to another day' }), p.pushed.map((x) => h('div', { class: 'au-o one' }, h('span', { class: 'au-ot' }, h('b', { text: task(x.id).text }), h('small', { text: `${nice(x.day)}${x.s != null ? ' at ' + K.tm(x.s) : ', no free gap yet: only the date moves'}` })), wcBtn('Keep it', () => setDraft('push', x.id, null), 'ghost sm', null, { 'aria-label': `Keep ${task(x.id).text} where it was` }))));
}

/** today's own check-in from the Habits part (read only): 'energy 2 of 5' or '5 h of sleep', else null */
function lowToday() {
  try { const c = ((api.store('habits', {}).get() || {}).checks || {})[clock().day]; if (!c) return null; if (c.energy >= 1 && c.energy <= 2) return `energy ${Math.round(c.energy)} of 5`; if (c.energy == null && c.sleep > 0 && c.sleep < 5.5) return `${Math.round(c.sleep * 10) / 10} h of sleep`; } catch (e) { /* the part is not there */ }
  return null;
}
/** the what-if: chips, then one plain sentence about what changes. The list under it shows that version */
function whatIf(base, p, cmp) {
  const { h } = api.ui, list = K.whatIfs(ctx({ what: null }), base), low = base.week || S.day !== clock().day ? null : lowToday();
  if (low) list.sort((a, b) => (b.k === 'tired') - (a.k === 'tired'));   // he wrote a low day in Habits: that question first, never switched on by itself
  if (!base.blocks.length || !list.length) return null;
  const same = (a, b) => !!a && !!b && a.k === b.k && a.day === b.day && a.id === b.id;
  const sec = h('section', { class: 'au-sec au-if' }, h('h3', { text: 'What if' }), h('div', { class: 'au-chips', role: 'group', 'aria-label': 'What if' }, list.map((w) => h('button', { type: 'button', 'aria-pressed': String(same(w, S.what)), onclick: () => { S.what = same(w, S.what) ? null : w; paint(true); } }, w.label))));
  if (low && !S.what && list[0].k === 'tired') sec.appendChild(h('p', { class: 'au-note', text: `You wrote ${low} today. "I am tired" moves the hard work to another day.` }));
  if (S.what && cmp) sec.appendChild(h('p', { class: 'au-then', role: 'status', text: then(base, p, cmp) }));
  return sec;
}
const names = (ids) => { const x = ids.slice(0, 2).map((id) => task(id).text); return ids.length > 2 ? `${x.join(', ')} and ${ids.length - 2} more` : x.join(' and '); };
function then(base, p, cmp) {
  const bits = [], gone = cmp.gone.filter((id) => !p.pushed.some((x) => x.id === id)), lateNow = p.blocks.filter((b) => b.late).length - base.blocks.filter((b) => b.late).length;
  if (gone.length) bits.push(`${names(gone)} ${gone.length === 1 ? 'drops' : 'drop'} out.`);
  if (cmp.fresh.length) bits.push(`${names(cmp.fresh)} ${cmp.fresh.length === 1 ? 'comes' : 'come'} in.`);
  if (cmp.moved.length) bits.push(gone.length || cmp.fresh.length ? `${cmp.moved.length} ${cmp.moved.length === 1 ? 'other moves' : 'others move'}.` : `Everything still fits, ${cmp.moved.length} ${cmp.moved.length === 1 ? 'task moves' : 'tasks move'}.`);
  if (lateNow > 0) bits.push(`${lateNow} would be late.`);
  if (!p.week && p.end != null && base.end != null && p.end !== base.end) bits.push(`Done by ${K.tm(p.end)}, not ${K.tm(base.end)}.`);
  return bits.length ? bits.join(' ') : 'Nothing changes. The plan holds.';
}

function rulesFold() {
  const { h, ico, icon, select } = api.ui, R = normRules((store().get() || {}).rules), P = api.ui.A.st.prefs, { C } = api;
  const set = (k, v) => { store().set({ ...(store().get() || {}), rules: { ...R, [k]: v } }); paint(true); };
  const pick = (label, k, opts) => { const L = opts.some((o) => o[0] === R[k]) ? opts : [[R[k], String(R[k])], ...opts], id = 'au-' + k; const s = select(L.map(([v, l]) => [String(v), l]), String(R[k]), (v) => set(k, Number(v && v.target ? v.target.value : v)), { id }); return h('div', { class: 'au-r' }, h('label', { for: id, text: label }), s); };
  const sw = (label, k, sub) => h('label', { class: 'au-r' }, h('span', {}, label, sub ? h('small', { text: sub }) : null), h('input', { type: 'checkbox', checked: R[k], onchange: (e) => set(k, e.target.checked) }));
  const min = (a, zero) => a.map((m) => [m, m ? K.span(m) : zero]), nq = K.session(S.day), pc = K.pace(api.ui.A.tasks);
  const f = h('details', { class: 'wc-fold au-rules' }, h('summary', {}, ico('sliders'), h('span', { class: 'ft' }, h('b', { text: 'How it plans' }), h('span', { text: `${C.fmtTime(P.wake)} to ${C.fmtTime(P.sleep)}, best in the ${P.peak}` })), (() => { const i = icon('chev-d'); i.classList.add('chev'); return i; })()),
    h('div', { class: 'wc-fold-b' },
      pick('Start after waking', 'ready', min([0, 15, 30, 45, 60, 90, 120], 'At once')), pick('Stop before bed', 'stop', min([0, 30, 60, 90, 120, 180], 'Up to bed')), pick('To get to a place', 'travel', min([0, 10, 15, 20, 30, 45, 60], 'No time')), pick('Break after', 'run', [[60, '1 h of tasks'], [100, '1 h 40 min of tasks'], [150, '2 h 30 min of tasks'], [240, '4 h of tasks']]), pick('Break length', 'brk', min([5, 10, 15, 20, 30])), pick('Extra tasks may fill', 'full', [[50, 'Half the free time'], [65, 'Two thirds of it'], [80, 'Most of it'], [100, 'All of it']]),
      sw('Get ahead', 'ahead', 'Adds tasks due soon when there is room'), sw('Keep the NQ open clear', 'nq', nq ? `${K.tm(nq.s)} to ${K.tm(nq.s + 30)}${nq.same ? '' : ' on this phone'}, no tasks then` : 'The market is closed on this day'),
      h('p', { class: 'au-note', text: `Events and set times never move.${pc ? ` Your last ${pc.n} timed tasks took ${pc.x.toFixed(1)}x what you guessed, so it plans with that.` : ' Finish 5 tasks with a length and the focus timer, and it plans with your real pace.'}` }),
      api.ui.wcBtn('Change my day and best hours', () => api.go('more/settings'), 'ghost')));
  f.open = !!S.rulesOpen; f.addEventListener('toggle', () => { S.rulesOpen = f.open; }); return f;
}

function use(p) {
  const { ui, C } = api, undo = ui.snap(), T = clock(), n = K.accept(ui.A.tasks, p, S.draft, T.ms), day = S.day, wk = p.week, s = store();
  s.set({ ...(s.get() || {}), last: { day, week: wk, at: T.ms, n } });
  S.draft = {}; S.what = null; ui.A.day = day;
  api.go(wk ? 'weekly' : 'daily', { day });
  ui.commit(`Planned ${n} task${n === 1 ? '' : 's'}${wk ? ' this week' : day === T.day ? '' : ' for ' + C.dayWordLc(day, T.day)}`, undo);
}

/** moved rows glide to their new place (transform only; none with reduced motion) */
function glide(old) {
  if (!old || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  root.querySelectorAll('.au-row[data-id]').forEach((e) => { const a = old.get(e.dataset.id), b = e.getBoundingClientRect().top; if (!e.animate) return; if (a == null) e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: 'ease-out' }); else if (Math.abs(a - b) > 2) e.animate([{ transform: `translateY(${a - b}px)` }, { transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.2,.8,.2,1)' }); });
}
function paint(keep) {
  if (!root || !root.isConnected) return; const { ui, C } = api, { h } = ui, T = clock();
  const old = keep ? new Map([...root.querySelectorAll('.au-row[data-id]')].map((e) => [e.dataset.id, e.getBoundingClientRect().top])) : null, cx = keep && root.querySelector('.au-chips') ? root.querySelector('.au-chips').scrollLeft : 0;
  const plain = planOf(ctx({ draft: {}, what: null })), stay = S.draft.redo ? null : stayOf(plain), base = touched() ? planOf(ctx({ what: null, stay })) : plain, p = S.what ? planOf(ctx({ stay: stayOf(base) })) : base, cmp = S.what ? K.compare(base, p) : S.draft.redo ? { ...K.compare({ ...plain, blocks: plain.kept.concat(plain.blocks) }, p), fresh: [], gone: [] } : null;
  const act = document.activeElement, held = act && root.contains(act) && act !== root ? (act.getAttribute('aria-label') || act.id || act.textContent) : '';
  shown = { plan: p }; ui.clear(root); root.classList.add('plx-auto');
  const tm = C.addDays(T.day, 1), sel = S.mode === 'week' ? 'week' : S.day === T.day ? 'today' : S.day === tm ? 'tm' : 'day', tabs = [['today', 'Today'], ['tm', 'Tomorrow'], ['week', S.mode === 'week' && S.day > T.day ? 'Next week' : '7 days']]; if (sel === 'day') tabs.splice(2, 0, ['day', nice(S.day)]);
  root.appendChild(ui.wcTabs(tabs, sel, (v) => { if (v === sel) return; S.draft = {}; S.what = null; S.mode = v === 'week' ? 'week' : 'day'; if (v !== 'day') S.day = v === 'tm' ? tm : T.day; paint(); }, 'What to plan'));
  const can = p.blocks.length + p.pushed.length > 0 || Object.keys(S.draft.skip || {}).length > 0, F = p.frames[0], sub = [];
  if (p.blocks.length && !p.week) sub.push(`Done by ${K.tm(p.end)}.`);
  if (p.blocks.length && !p.week) sub.push(`${K.span(p.work)} of work, ${K.span(p.left)} still free.`);
  if (p.blocks.length && p.week) { const f = p.frames.slice().sort((a, b) => b.used - a.used)[0]; sub.push(`${K.span(p.work)} of work.`); if (p.blocks.length > 2) sub.push(`${nice(f.day)} is the fullest, ${K.span(f.used)}.`); }
  const st = p.week || !p.blocks.length ? null : K.strain(p, 1.25);
  const hero = h('section', { class: 'au-hero' }, h('h2', { text: K.headline(p, T.day) }), sub.length ? h('p', { text: sub.join(' ') }) : h('p', { text: emptyWord(p) }));
  if (!p.week) hero.appendChild(strip(F, p.blocks, true));
  const acts = h('div', { class: 'au-acts' });
  if (can) acts.appendChild(ui.wcBtn(S.what ? 'Use this version' : p.week ? 'Plan my week' : 'Use this plan', () => use(p), '', 'check'));
  if (touched()) acts.appendChild(ui.wcBtn('Start again', () => { S.draft = {}; paint(true); }, 'ghost'));
  else if (p.kept.length && !S.what) acts.appendChild(ui.wcBtn('Re-plan it all', () => { S.draft = { redo: true }; const at = (l) => l.map((b) => `${b.id}${b.day}${b.s}`).sort().join(), n = planOf(ctx({ what: null })); if (at(n.blocks) === at(p.kept)) { S.draft = {}; api.toast('This is still the best plan'); return; } paint(true); }, can ? 'ghost' : 'soft', 'refresh'));
  if (!can && !p.kept.length && !p.out.length) acts.appendChild(ui.wcBtn('Add a task', () => (ui.quickAdd ? ui.quickAdd() : api.go('daily')), 'soft', 'plus'));
  if (acts.firstChild) hero.appendChild(acts);
  root.appendChild(hero);
  const add = (n) => { if (n) root.appendChild(n); };
  add(outRows(p)); add(pushedRows(p)); add(whatIf(base, p, cmp));
  if (p.week) add(weekList(p, cmp)); else {
    const rows = timeline(p, F, cmp), any = rows.some((x) => x.classList.contains('au-row')); if (any) add(h('section', { class: 'au-sec' }, h('h3', { text: nice(S.day) }), h('div', { class: 'au-list' }, rows)));
    if (st) add(h('p', { class: 'au-note', text: st.ok ? `If every task takes a quarter longer, you are still done by about ${K.tm(Math.ceil(st.end / 5) * 5)}.` : `Tight: if every task takes a quarter longer, ${names(st.spill)} will not fit.` }));
    if (F.mkt && any) add(h('p', { class: 'au-note', text: `NQ cash session: ${K.tm(F.mkt.s)} to ${K.tm(F.mkt.e)}${F.mkt.same ? '' : ' on this phone'}. For information only.` }));
  }
  if (p.inbox) add(h('div', { class: 'au-inbox' }, h('p', { class: 'au-note', text: `${p.inbox} in your inbox ${p.inbox === 1 ? 'has' : 'have'} no date, so not planned.` }), h('button', { type: 'button', class: 'au-a', onclick: () => api.go('tasks') }, 'See')));
  add(rulesFold());
  const chips = root.querySelector('.au-chips'); if (chips && cx) chips.scrollLeft = cx;
  if (held) { const e = [...root.querySelectorAll('button, select, input, summary')].find((x) => (x.getAttribute('aria-label') || x.id || x.textContent) === held); if (e) e.focus({ preventScroll: true }); }
  glide(old);
}
function emptyWord(p) {
  if (p.out.some((o) => !o.wait)) return p.frames[0].free < 15 ? 'See below where the rest can go.' : 'The gaps are too short. Cut one down or move it.';
  if (p.kept.length) return `${p.kept.length} task${p.kept.length === 1 ? ' has its' : 's have their'} time. New ones show up here.`;
  return 'Every open task with a date is done or has its time.';
}
function weekList(p, cmp) {
  const { h } = api.ui, was = new Map((cmp ? cmp.moved : []).map((m) => [m.id, m.from])), fresh = new Set(cmp ? cmp.fresh : []);
  return h('section', { class: 'au-sec' }, p.frames.map((F) => {
    const B = p.blocks.filter((b) => b.day === F.day), k = p.kept.filter((b) => b.day === F.day), off = F.free < 15, w = B.reduce((a, b) => a + b.e - b.s, 0) + k.reduce((a, b) => a + b.e - b.s, 0);
    return h('div', { class: 'au-day' }, h('div', { class: 'hd' }, h('h3', { text: nice(F.day) }), h('span', { text: off ? 'No free time' : w ? `${K.span(w)} of tasks` : 'Nothing planned' })), strip(F, B, false),
      k.map((b) => h('div', { class: 'au-row fx k' }, h('span', { class: 'tm' }, K.tm(b.s)), h('span', { class: 'tx' }, h('b', { text: b.title }), h('small', { text: 'already planned' })))),
      B.map((b) => { const f = was.get(b.id); return row(b, f ? `was ${api.C.WD[api.C.dow(f.day)]} ${K.tm(f.s)}` : fresh.has(b.id) ? 'new in this version' : '', true); }));
  }));
}

/* ------------------------------------------------------------------ the module */
function boot(a) { api = a; if (!K) K = make(a.C); }
/** which day he meant: the link's, else the one he was looking at; never a past one, and tomorrow when today is over */
function settle(path) {
  const A = api.ui.A, T = clock(), { C } = api, m = /^(week)?\/?(\d{4}-\d\d-\d\d)?$/.exec(path || '') || [];
  S.draft = {}; S.what = null; S.mode = m[1] ? 'week' : 'day';
  const seen = C.validDay(A.day || '') && A.day > T.day && C.daysBetween(T.day, A.day) <= 13 ? A.day : T.day;
  S.day = m[2] && C.validDay(m[2]) ? m[2] : S.mode === 'week' ? (C.weekStart(seen) > T.day ? C.weekStart(seen) : T.day) : seen;
  if (S.day < T.day || S.day > C.addDays(T.day, 730)) S.day = T.day;
  if (S.mode === 'day' && S.day === T.day && !m[2]) { const F = K.planDay(ctx({ draft: {}, what: null }), T.day).frames[0]; if (F.to - F.from < 30) S.day = C.addDays(T.day, 1); }
}
export default {
  id: 'auto', title: 'Plan', line: 'Your tasks, placed around your day', slots: ['week-top'], order: 20, fold: false,   // one line, and none at all when there is nothing to say
  glance(a) { boot(a); const l = lineFor(a.slot); return l ? l.t.replace(' have no time yet', ' to place') : ''; },
  mount(el, a) { boot(a); drawLine(el, a.slot); },
  update(a) { boot(a); drawLine(a.el, a.slot); },
  unmount() { lines.clear(); },
  page(el, a) {
    boot(a); root = ui0('div', el); settle(a.path); paint();
    /* he changed a task from here, another page wrote the store, or the clock moved on */
    let was = a.ui.A.savedAt, min = clock().min; const look = () => { const T = clock(); if (!root || document.querySelector('#sheet[open]') || (root.contains(document.activeElement) && /^(INPUT|SELECT)$/.test(document.activeElement.tagName))) return; if (a.ui.A.savedAt !== was || (T.min !== min && T.min % 5 === 0)) { was = a.ui.A.savedAt; if (S.day < T.day) S.day = T.day; paint(true); } min = T.min; };
    a.every(700, look);
  },
  closePage() { root = null; shown = null; },
};
const ui0 = (tag, el) => { const e = document.createElement(tag); el.appendChild(e); return e; };
export { hint };
