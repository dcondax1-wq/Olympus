/* THE REVIEW, the pure half (wave 12-26, lane p-review): what was planned, what was done, where the time went, the hours that work, the
 * words of the weekly review, a year of days. No DOM, no storage: node tests import it (tests/test_w26_p-review.mjs). C = plancore.js, handed in.
 * Every number comes from his own entries. Too little history gives { enough: false } with how much there is and how much it needs. */

export const BLANK = { days: {}, draft: null };       // days: { 'YYYY-MM-DD': { mark 0-5, why, at, secs, moved } } = the evenings he closed; the words go into the planner's own reviews
export const MARKS = ['', 'Rough', 'Slow', 'Okay', 'Good', 'Great'];
export const REASONS = ['Ran out of time', 'Too big', 'Waiting on someone', 'Something urgent came up', 'No energy', 'Not important after all'];
export const NIGHT_END = 240;                          // before 4 AM the evening still belongs to the day before
export const HOURS_MIN = 20, HOURS_DAYS = 7;           // the smallest history that says anything about his best hours
const pl = (n, w, many) => `${n} ${n === 1 ? w : many || w + 's'}`;
export const plural = pl;
/** a long name inside a sentence: cut at a word */
export const short = (s, n) => { const m = n || 44; if (s.length <= m) return s; const c = s.slice(0, m - 1), i = c.lastIndexOf(' '); return (i > m / 2 ? c.slice(0, i) : c).replace(/[\s,.:;-]+$/, '') + '…'; };
const list = (a, n) => { const x = a.slice(0, n).map((v) => short(v)), r = a.length - x.length; return r > 0 ? `${x.join(', ')} and ${r} more` : x.length > 1 ? `${x.slice(0, -1).join(', ')} and ${x[x.length - 1]}` : x[0] || ''; };
export const listWords = list;

/** the day the evening closes, and the one after it (at 1 AM he is still closing yesterday) */
export function closingDay(C, now) { const day = now.min < NIGHT_END ? C.addDays(now.day, -1) : now.day; return { day, next: C.addDays(day, 1), late: day !== now.day }; }

/* ------------------------------------------------------------------ planned against done */
const DAY = /^\d{4}-\d{2}-\d{2}/;
/** the day a tick counts for: a task of the day before, ticked before 4 AM, counts for that day */
export const doneDay = (C, t) => { if (!t.done || !t.doneAt) return ''; const w = new Date(t.doneAt), d = C.dayOf(w); return t.due && t.due < d && w.getHours() * 60 < NIGHT_END ? C.addDays(d, -1) : d; };
/** every day a task was ever planned for: its date, its pin, its block, and the days it was moved away from */
export function plannedDays(t) {
  const s = new Set(); if (t.due) s.add(t.due); if (t.top) s.add(t.top); if (t.block) s.add(t.block.day);
  for (const x of t.history || []) { if (x.a !== 'moved' && x.a !== 'planned') continue; const m = DAY.exec(x.d); if (m) s.add(m[0]); }
  return [...s].sort();
}
export const timesMoved = (t) => (t.history || []).filter((x) => x.a === 'moved' && DAY.test(x.d)).length;

/** a week: seven days of planned tasks, each once, on the first day it was planned for.
 *  kept = done by that day (in time) · late = done later in the week · moved = left the week · open = its days are over and it is still open · ahead = still to come */
export function week(C, tasks, st, ws, today) {
  const we = C.addDays(ws, 6), days = Array.from({ length: 7 }, (_, i) => ({ day: C.addDays(ws, i), items: [], extra: [], future: C.addDays(ws, i) > today })), at = (d) => days[C.daysBetween(ws, d)], tops = new Map();
  for (const x of days) for (const p of C.dayPlan(st, x.day).top3) if (p.text && p.task) tops.set(p.task, (tops.get(p.task) || []).concat(x.day));
  const n = { kept: 0, late: 0, moved: 0, open: 0, ahead: 0, extra: 0 }, finished = [];
  for (const t of tasks) {
    const dd = doneDay(C, t), inWeek = dd && dd >= ws && dd <= we && dd <= today, tp = tops.get(t.id) || [], P = plannedDays(t).concat(tp).filter((d) => d >= ws && d <= we).sort();
    if (inWeek) finished.push(t);
    if (!P.length) { if (inWeek) { at(dd).extra.push({ id: t.id, text: t.text }); n.extra++; } continue; }
    const last = P[P.length - 1]; let s;
    if (dd) s = dd <= P[0] ? 'kept' : dd <= we ? 'late' : 'moved';
    else if (t.done) s = 'kept';
    else if (t.status === 'someday' || t.status === 'waiting' || t.due > we || (!t.due && !t.top && !t.block && !tp.length)) s = 'moved';
    else s = last >= today ? 'ahead' : 'open';
    n[s]++; at(P[0]).items.push({ id: t.id, text: t.text, s, moves: timesMoved(t) });
  }
  /* the lines of a day's top three that are no task of their own */
  for (const x of days) C.dayPlan(st, x.day).top3.forEach((p, i) => { if (!p.text || (p.task && tasks.some((t) => t.id === p.task))) return; const s = p.done ? 'kept' : x.day >= today ? 'ahead' : 'open'; n[s]++; x.items.push({ id: `top:${x.day}:${i}`, text: p.text, s, moves: 0 }); });
  const rank = { kept: 0, late: 1, moved: 2, open: 3, ahead: 4 }; for (const x of days) x.items.sort((a, b) => rank[a.s] - rank[b.s]);
  const due = n.kept + n.late + n.moved + n.open, done = n.kept + n.late;
  return { ws, we, days, n, due, done, pct: due ? Math.round((done / due) * 100) : null, finished, ahead: n.ahead };
}
/** the weeks before this one that have something planned, newest last (for "against last week" and the small trend) */
export function trend(C, tasks, st, ws, today, k) {
  const out = []; for (let i = k || 7; i >= 0; i--) { const w = week(C, tasks, st, C.addDays(ws, -7 * i), today); out.push({ ws: w.ws, due: w.due, done: w.done, pct: w.pct, finished: w.finished.length }); }
  return out;
}

/* ------------------------------------------------------------------ time by area */
const CAL_AREA = { work: 'work', business: 'business', personal: 'personal', fitness: 'fitness', trading: 'trading' }, FIX_AREA = { work: 'work', gym: 'fitness', family: 'personal' };
const cut = (iv, busy) => { let L = [iv]; for (const [a, b] of busy) L = L.flatMap(([x, y]) => (b <= x || a >= y ? [[x, y]] : [[x, Math.max(x, a)], [Math.min(y, b), y]].filter(([p, q]) => q > p))); return L.reduce((n, [x, y]) => n + y - x, 0); };
/** minutes by area from three sources that never count twice: focus = timed by him · cal = on his calendar, now over · set = the length on a finished task without a timer */
export function byArea(C, tasks, st, from, to, today, nowMin) {
  const byId = new Map(tasks.map((t) => [t.id, t])), R = new Map(), add = (id, k, m) => { if (m <= 0) return; if (!R.has(id)) R.set(id, { id, focus: 0, cal: 0, set: 0, sum: 0 }); const x = R.get(id); x[k] += m; x.sum += m; };
  const busy = {}, timed = new Set();
  for (const s of st.focus) {
    if (s.imported || !s.mins) continue; const d0 = new Date(s.start), d = C.dayOf(d0); if (d < from || d > to) continue;
    const t = byId.get(s.task), a = d0.getHours() * 60 + d0.getMinutes(); if (s.task) timed.add(s.task); (busy[d] ||= []).push([a, a + s.mins]); add(t ? t.dept : '', 'focus', s.mins);
  }
  for (let d = from; d <= to && d <= today; d = C.addDays(d, 1)) {
    const over = d < today ? 1440 : nowMin, B = busy[d] || [];
    const ev = C.expand(st.events, d, d).filter((e) => e.start && e.end && e.cal !== 'sleep' && e.cal !== 'breaks').map((e) => ({ s: C.toMin(e.start), e: Math.min(over, C.toMin(e.end)), id: CAL_AREA[e.cal] || '' }));
    const fx = C.fixedOn(st.prefs.fixed, d).filter((f) => f.kind !== 'sleep').map((f) => ({ s: f.s, e: Math.min(over, f.e), id: FIX_AREA[f.kind] || '' }));
    for (const x of ev.concat(fx)) { if (x.e <= x.s) continue; add(x.id, 'cal', cut([x.s, x.e], B)); B.push([x.s, x.e]); }
  }
  for (const t of tasks) { const d = doneDay(C, t); if (d && d >= from && d <= to && !timed.has(t.id)) add(t.dept, 'set', t.actual || t.est || 0); }
  const name = (id) => (C.DEPTS.find((x) => x[0] === id) || [, 'No area'])[1], rows = [...R.values()].map((x) => ({ ...x, name: name(x.id) })).sort((a, b) => b.sum - a.sum);
  const tot = (k) => rows.reduce((n, x) => n + x[k], 0); return { rows, focus: tot('focus'), cal: tot('cal'), set: tot('set'), sum: tot('sum') };
}

/* ------------------------------------------------------------------ the hours that work */
/** when he finishes things: ticks and focus sessions of the last 8 weeks. Three or more ticks within 10 minutes are a tidy-up, not work, and evenings
 *  closed here tick in one go: both stay out. A pattern counts only when chance alone would show one that strong less than 1 time in 20. */
export function hours(C, tasks, st, own, today, back) {
  const from = C.addDays(today, -((back || 56) - 1)), closed = new Set(Object.values((own && own.days) || {}).map((x) => x.tick || x.at)), P = [], days = new Set(), byTask = new Set();
  const put = (ms) => { const d = new Date(ms); P.push(d.getHours()); days.add(C.dayOf(d)); };
  for (const s of st.focus) { if (s.imported || s.mins < 10) continue; const d = C.dayOf(new Date(s.start)); if (d < from || d > today) continue; put(s.start + s.mins * 3e4); if (s.task) byTask.add(s.task + d); }
  const T = tasks.filter((t) => { const d = doneDay(C, t); return d && d >= from && d <= today && !closed.has(t.doneAt); }).sort((a, b) => a.doneAt - b.doneAt);
  let batch = 0;
  for (let i = 0; i < T.length;) { let j = i; while (j + 1 < T.length && T[j + 1].doneAt - T[i].doneAt <= 6e5) j++; if (j - i >= 2) batch += j - i + 1; else for (let k = i; k <= j; k++) if (!byTask.has(T[k].id + doneDay(C, T[k]))) put(T[k].doneAt); i = j + 1; }
  const bins = Array(24).fill(0); for (const x of P) bins[x]++;
  const n = P.length, out = { bins, n, days: days.size, batch, need: HOURS_MIN, enough: n >= HOURS_MIN && days.size >= HOURS_DAYS, clear: false, best: null };
  if (!out.enough) return out;
  const W = C.dayWindow(st.prefs), a = Math.floor(W.wake / 60), b = Math.max(a + 4, Math.ceil(W.sleep / 60)), best = (h) => { let s = a, m = -1; for (let i = a; i < b - 1; i++) { const v = h[i] + h[i + 1]; if (v > m) { m = v; s = i; } } return { s, v: m }; };
  const top = best(bins); let seed = 7, hit = 0; const N = 400, rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; }, m = Math.min(n, 400), goal = (top.v / n) * m;
  for (let i = 0; i < N; i++) { const h = Array(25).fill(0); for (let k = 0; k < m; k++) h[a + Math.floor(rnd() * (b - a))]++; if (best(h).v >= goal) hit++; }
  out.best = { from: top.s, to: top.s + 2, n: top.v, pct: Math.round((top.v / n) * 100), even: Math.round((2 / (b - a)) * 100) }; out.luck = hit / N; out.clear = hit / N < 0.05;
  return out;
}
export function hourWord(h) { const x = ((h % 24) + 24) % 24; return `${x % 12 || 12} ${x < 12 ? 'AM' : 'PM'}`; }

/* ------------------------------------------------------------------ guessing the length of things */
/** finished tasks with a length set and time really spent (timer or entered): how much longer things take than he thinks. Needs 6. */
export function guess(tasks, st) {
  const m = new Map(); for (const s of st.focus) if (!s.imported && s.task) m.set(s.task, (m.get(s.task) || 0) + s.mins);
  let e = 0, r = 0, n = 0; for (const t of tasks) { const real = t.actual || m.get(t.id); if (t.done && t.est && real) { e += t.est; r += real; n++; } }
  return { n, enough: n >= 6, ratio: e ? r / e : null };
}

/** on which weekday the plan holds and on which it does not, last 8 weeks. Named only when the gap is far beyond luck (z of 3 or more: 21 pairs are compared) */
export function weekdays(C, tasks, st, ws, today) {
  const R = [1, 2, 3, 4, 5, 6, 0].map((d) => ({ d, due: 0, done: 0 })); for (let i = 0; i < 8; i++) week(C, tasks, st, C.addDays(ws, -7 * i), today).days.forEach((x, k) => { for (const t of x.items) if (t.s !== 'ahead') { R[k].due++; if (t.s === 'kept') R[k].done++; } });
  const L = R.filter((x) => x.due >= 8).map((x) => ({ ...x, pct: Math.round((x.done / x.due) * 100) })).sort((a, b) => b.pct - a.pct); if (L.length < 2) return null;
  const a = L[0], b = L[L.length - 1], q = (a.done + b.done) / (a.due + b.due), se = Math.sqrt(q * (1 - q) * (1 / a.due + 1 / b.due)); return se && (a.done / a.due - b.done / b.due) / se >= 3 ? { best: a, worst: b } : null;
}
/** how many tasks he finishes on a normal day (the middle one of the days with a tick, last 4 weeks). Needs 7 such days. */
export function pace(C, tasks, today) {
  const m = {}, from = C.addDays(today, -28); for (const t of tasks) { const d = doneDay(C, t); if (d >= from && d < today) m[d] = (m[d] || 0) + 1; } const v = Object.values(m).sort((a, b) => a - b);
  return { n: v.length, enough: v.length >= 7, mid: v.length ? v[Math.floor(v.length / 2)] : 0 };
}

/* ------------------------------------------------------------------ wins */
export function wins(C, tasks, st, W, T, today) {
  const kept = C.winsOfWeek(st, W.ws), have = new Set(kept.map((w) => w.text.toLowerCase())), out = [], add = (text, why, kind) => { const k = C.clip(text, 160); if (k && !have.has(k.toLowerCase())) { have.add(k.toLowerCase()); out.push({ text: k, why, kind: kind || 'other' }); } };
  const goals = new Map(st.goals.map((g) => [g.id, g])), plan = C.weekPlan(st, W.ws);
  for (const p of plan.priorities) if (p.text && p.done) add(p.text, 'A priority of this week, done', 'milestone');
  for (const t of W.finished) if (t.prio === 1) add(t.text, 'Your highest priority, done', t.dept === 'business' ? 'business' : t.dept === 'money' ? 'money' : 'other');
  for (const t of W.finished) if (t.goal && goals.has(t.goal)) add(t.text, `Moves "${goals.get(t.goal).title}"`, 'milestone');
  const before = T.filter((x) => x.ws < W.ws && x.finished > 0); if (before.length >= 3 && W.finished.length > Math.max(...before.map((x) => x.finished))) add(`${W.finished.length} tasks finished in one week`, `More than in any of the ${before.length} weeks before`, 'milestone');
  if (W.we <= today) for (const h of st.habits) { if (h.archived) continue; let c = 0; for (let i = 0; i < 7; i++) { const d = C.addDays(W.ws, i); if (st.habitLog[d] && st.habitLog[d][h.id]) c++; } if (c >= (h.per === 'week' ? h.target : 7)) add(`${h.name}: ${c} of 7 days`, 'The full week', 'other'); }
  return { kept, ideas: out.slice(0, 6) };
}

/* ------------------------------------------------------------------ what next week could be */
export function nextIdeas(C, tasks, st, W, today) {
  const nx = C.addDays(W.ws, 7), end = C.addDays(nx, 6), out = [], seen = new Set(), add = (text, why, s) => { const k = C.clip(text, 140); if (k && !seen.has(k.toLowerCase())) { seen.add(k.toLowerCase()); out.push({ text: k, why, s }); } };
  for (const p of C.weekPlan(st, W.ws).priorities) if (p.text && !p.done) add(p.text, 'A priority this week, still open', 1e4);
  for (const g of st.goals) if (!g.done && !g.archived && g.next) add(g.next, `Next step of "${g.title}"`, 5e3 - (g.deadline ? Math.max(0, C.daysBetween(today, g.deadline)) : 900));
  for (const t of tasks) { if (t.done || t.status === 'someday' || t.status === 'waiting' || t.recur) continue; const soon = t.due && t.due <= end; if (t.prio === 1 || t.goal || (soon && t.prio === 2)) add(t.text, t.due && t.due < today ? `Was due ${C.dayShort(t.due)}` : soon ? `Due ${C.dayShort(t.due)}` : t.prio === 1 ? 'Highest priority' : 'Moves a goal', C.score(t, today)); }
  return out.sort((a, b) => b.s - a.s).slice(0, 6);
}

/* ------------------------------------------------------------------ the review writes itself */
/** the four answers of the planner's own weekly review, drafted from his entries. Nothing to say = ''. ctx = what goalProgress needs. */
export function draft(C, tasks, st, own, W, T, ctx, today, nowMin) {
  const A = byArea(C, tasks, st, W.ws, W.we, today, nowMin), a = { done: '', loops: '', next: '', goals: '' }, wk = C.weekPlan(st, W.ws).review, q = [];
  if (wk.done.trim()) q.push(wk.done.trim());
  if (W.finished.length) {
    const big = W.finished.filter((t) => t.prio === 1 || t.goal || t.project).concat(W.finished.filter((t) => t.prio === 2)).map((t) => t.text), names = [...new Set(big.length ? big : W.finished.slice().sort((x, y) => (y.est || 0) - (x.est || 0)).map((t) => t.text))];
    q.push(`Finished ${pl(W.finished.length, 'task')}${W.due ? `, and ${W.done} of the ${W.due} I had planned (${W.pct}%)` : ''}. ${big.length ? 'What counted' : 'Among them'}: ${list(names, 3)}.`);
  } else if (W.due) q.push(`Planned ${pl(W.due, 'task')}, finished none of them${W.we >= today ? ' yet' : ''}.`);
  const last = T[T.length - 2]; if (last && last.due >= 5 && W.due >= 5 && last.pct !== W.pct) q.push(`${W.pct > last.pct ? 'Better' : 'Less'} than the week before (${last.pct}%).`);
  if (A.focus >= 30) { const f = A.rows.slice().sort((x, y) => y.focus - x.focus)[0]; q.push(`${C.fmtDur(A.focus)} of timed focus${f.id && f.focus ? `, most of it on ${f.name}` : ''}.`); }
  a.done = q.join('\n');
  const L = []; if (wk.problems.trim()) L.push(wk.problems.trim());
  const open = W.days.flatMap((x) => x.items).filter((x) => x.s === 'open').map((x) => x.text); if (open.length) L.push(`Still open: ${list(open, 4)}.`);
  const pushed = tasks.filter((t) => !t.done && t.status !== 'someday' && timesMoved(t) >= 3).sort((x, y) => timesMoved(y) - timesMoved(x)); if (pushed.length) L.push(`Moved again and again: ${list(pushed.map((t) => `${short(t.text, 34)} (${timesMoved(t)} times)`), 2)}. Do it first, make it smaller, or drop it.`);
  const wait = C.waitingOpen(st, tasks); if (wait.length) L.push(`Waiting on: ${list(wait.map((x) => (x.who ? `${short(x.text, 30)} (${x.who})` : x.text)), 3)}.`);
  const idle = st.goals.filter((g) => !g.done && !g.archived && tasks.some((t) => t.goal === g.id && !t.done) && !W.finished.some((t) => t.goal === g.id)); if (idle.length && W.we <= C.addDays(today, 2)) L.push(`No task finished this week for: ${list(idle.map((g) => g.title), 3)}.`);
  const why = reasons(C, own, W.ws, W.we); if (why.length && why[0].n > 1) L.push(`Most common reason things moved: ${why[0].text.toLowerCase()} (${why[0].n} evenings).`);
  a.loops = L.join('\n');
  if (wk.next.trim()) a.next = wk.next.trim();
  const G = st.goals.filter((g) => !g.done && !g.archived && g.level !== 'vision').map((g) => ({ g, p: C.goalProgress(g, ctx) })).filter((x) => x.p.pct != null).sort((x, y) => (x.g.deadline || '9').localeCompare(y.g.deadline || '9')).slice(0, 4);
  a.goals = G.map(({ g, p }) => { const pace = C.goalPace(g, p.pct, today); return `${g.title}: ${p.pct}%${pace ? (pace.ok ? ', on pace' : ', behind') : ''}${g.deadline ? `, due ${C.dayShort(g.deadline)}` : ''}.`; }).join('\n');
  return a;
}
export function reasons(C, own, from, to) { const m = {}; for (const [d, x] of Object.entries((own && own.days) || {})) if (d >= from && d <= to && x.why) m[x.why] = (m[x.why] || 0) + 1; return Object.entries(m).map(([text, n]) => ({ text, n })).sort((a, b) => b.n - a.n); }
/** the lines he wrote in the evenings of a week, oldest first */
export function evenings(C, st, from, to) { return st.reviews.filter((r) => (r.kind === 'evening' || r.kind === 'daily') && r.day >= from && r.day <= to).sort((a, b) => a.day.localeCompare(b.day)).map((r) => ({ day: r.day, good: r.a.wins || r.a.well || '', lesson: r.a.lesson || r.a.improve || '' })).filter((x) => x.good || x.lesson); }

/* ------------------------------------------------------------------ the evening */
/** what is still open for the day: first today's, then the late ones, the oldest last */
export function loose(C, tasks, day) {
  const now = tasks.filter((t) => C.isToday(t, day) && t.status !== 'waiting').sort(C.sortTasks), late = tasks.filter((t) => C.isOverdue(t, day) && t.status !== 'waiting').sort((a, b) => b.due.localeCompare(a.due) || C.sortTasks(a, b));
  return { now, late, all: now.concat(late) };
}
/** tomorrow after his choices: what is on it, the minutes it needs, the minutes that are free */
export function tomorrow(C, tasks, st, next, picks, now) {
  const p = picks || {}, on = tasks.filter((t) => !t.done && p[t.id] !== 'done' && p[t.id] !== 'later' && t.status !== 'someday' && t.status !== 'waiting' && (t.due === next || t.top === next || (t.block && t.block.day === next) || p[t.id] === 'next'));
  const def = st.prefs.defEst || 30, need = on.filter((t) => !(t.due === next && t.time) && !(t.block && t.block.day === next)).reduce((n, t) => n + (t.est || def), 0);
  const free = C.freeLeft(next, st, tasks, now.min, now.day), events = C.expand(st.events, next, next).filter((e) => e.start);
  return { on: on.sort((a, b) => C.score(b, next) - C.score(a, next)), need, free, over: Math.max(0, need - free), events };
}
/** writes the evening into the planner's own data (the caller saves): ticks, moves, the first task pinned, the evening review */
export function close(C, tasks, st, d, now) {
  const late = C.dayOf(new Date(now.ms)) !== d.day, end = d.day.split('-').map(Number), tick = late ? new Date(end[0], end[1] - 1, end[2], 23, 59).getTime() : now.ms;   // after midnight a tick still belongs to the day he closes
  const r = { done: 0, moved: 0, later: 0, first: '', tick }, ids = (k) => Object.keys(d.picks || {}).filter((id) => d.picks[id] === k && tasks.some((t) => t.id === id && !t.done)), day = d.day, next = C.addDays(day, 1);
  for (const id of ids('done')) if (C.complete(tasks, id, tick, day).task) r.done++;
  r.moved = C.moveTasks(tasks, ids('next'), next, now.ms);
  const L = ids('later'), again = L.filter((id) => tasks.find((t) => t.id === id).recur); r.later = C.setStatus(tasks, L.filter((id) => !again.includes(id)), 'someday', now.ms);
  for (const id of again) { const t = tasks.find((x) => x.id === id); let to = C.nextDue(t.recur, t.due || day), g = 0; while (to && to <= day && g++ < 800) to = C.nextDue(t.recur, to); r.later += to ? C.moveTasks(tasks, [id], to, now.ms) : C.setStatus(tasks, [id], 'someday', now.ms); }   // a repeating task skips to its next time: in Later it would never come back
  let f = tasks.find((t) => t.id === d.first && !t.done); const typed = C.clip(d.firstText, 200);
  if (!f && typed) { f = C.makeTask({ text: typed, due: next, top: next }, now.ms); if (f) tasks.push(f); }
  if (f) { f.top = next; if (!f.due || f.due < next) { f.due = next; f.block = null; } if (f.status === 'someday' || f.status === 'inbox' || f.status === 'today') f.status = ''; r.first = f.text; }
  /* words he already wrote for this evening stay: a field he did not touch keeps the whole old text, a changed one changes its first line only */
  const ex = st.reviews.find((x) => x.kind === 'evening' && x.day === day), a = ex ? { ...ex.a } : {}, was = d.was || {}, put = (k, v) => { const x = String(v || '').trim().slice(0, 1500); if (x) a[k] = x; else delete a[k]; };
  for (const [k, q] of [['wins', 'good'], ['lesson', 'lesson']]) if ((d[q] || '').trim() !== (was[q] || '').trim()) put(k, [(d[q] || '').trim(), ...String(a[k] || '').split('\n').slice(1)].filter(Boolean).join('\n'));
  if (r.first) put('first', r.first); else if (d.hadFirst) delete a.first;
  if (d.why && (r.moved || r.later)) { const mine = /^\d+ tasks? moved\. [^\n]*$/, own = String(a.miss || '').split('\n').filter((x) => x.trim() && !mine.test(x)); put('miss', own.concat(`${pl(r.moved + r.later + (d.before || 0), 'task')} moved. ${d.why}.`).join('\n')); }
  if (ex) { ex.a = a; ex.at = now.ms; } else if (Object.keys(a).length) st.reviews.push({ id: C.newId('r'), kind: 'evening', day, a, at: now.ms });
  return r;
}
/** the evening he closed, or null when the planner's own Undo took it back since (also after a reload): then nothing of it is left in his plan */
export function shutOf(st, tasks, own, day) {
  const x = own.days[day]; if (!x || !x.trace) return x || null;
  return st.reviews.some((r) => r.kind === 'evening' && r.day === day && r.at >= x.at) || tasks.some((t) => t.doneAt === x.tick || (t.history || []).some((q) => q.t === x.at || q.t === x.tick)) ? x : null;
}
/** evenings closed in a row, up to today (a day not over yet does not break it) */
export function run(C, own, day) { let n = 0, d = own.days[day] ? day : C.addDays(day, -1); while (own.days[d] && n < 999) { n++; d = C.addDays(d, -1); } return n; }

/* ------------------------------------------------------------------ the year in pixels */
export const YEAR_KINDS = [['done', 'Finished'], ['focus', 'Focus'], ['habits', 'Habits'], ['mark', 'The day']];
/** one level (0 = nothing written, 1 to 4) for each day of a year, by kind */
export function year(C, tasks, st, own, y, kind, today) {
  const V = {}, add = (d, v) => { if (d.startsWith(y + '-') && d <= today) V[d] = (V[d] || 0) + v; }, H = st.habits.filter((h) => !h.archived && h.per === 'day');
  if (kind === 'done') for (const t of tasks) { const d = doneDay(C, t); if (d) add(d, 1); }
  if (kind === 'focus') for (const s of st.focus) if (!s.imported) add(C.dayOf(new Date(s.start)), s.mins);
  if (kind === 'mark') for (const d of Object.keys(own.days)) if (own.days[d].mark) add(d, own.days[d].mark);
  if (kind === 'habits') for (const d of Object.keys(st.habitLog)) { const live = H.filter((h) => !h.created || h.created <= d); if (live.length) { const c = live.filter((h) => st.habitLog[d][h.id]).length; if (c) add(d, Math.round((c / live.length) * 100)); } }
  const lv = { done: (v) => (v >= 7 ? 4 : v >= 4 ? 3 : v >= 2 ? 2 : 1), focus: (v) => (v >= 180 ? 4 : v >= 90 ? 3 : v >= 45 ? 2 : 1), habits: (v) => (v >= 100 ? 4 : v >= 67 ? 3 : v >= 34 ? 2 : 1), mark: (v) => (v >= 5 ? 4 : v >= 4 ? 3 : v >= 3 ? 2 : 1) }[kind];
  const days = Object.keys(V).filter((d) => V[d] > 0).sort(); let top = ''; for (const d of days) if (!top || V[d] > V[top]) top = d;
  return { V, level: (d) => (V[d] > 0 ? lv(V[d]) : 0), n: days.length, top, first: days[0] || '', sum: days.reduce((n, d) => n + V[d], 0) };
}
export const LEGEND = { done: ['1', '2 to 3', '4 to 6', '7 or more'], focus: ['under 45 min', '45 min', '1 h 30', '3 h or more'], habits: ['a few', 'a third', 'two thirds', 'all of them'], mark: ['rough, slow', 'okay', 'good', 'great'] };
/** everything known about one day */
export function dayFacts(C, tasks, st, own, day) {
  const done = tasks.filter((t) => doneDay(C, t) === day), foc = st.focus.filter((s) => !s.imported && C.dayOf(new Date(s.start)) === day), H = st.habits.filter((h) => !h.archived && h.per === 'day' && (!h.created || h.created <= day)), log = st.habitLog[day] || {};
  const r = st.reviews.find((x) => x.day === day && x.kind === 'evening') || st.reviews.find((x) => x.day === day && x.kind === 'daily');
  return { done, focus: foc.reduce((n, s) => n + s.mins, 0), habits: [H.filter((h) => log[h.id]).length, H.length], mark: (own.days[day] || {}).mark || 0, closed: own.days[day] || null, said: r ? r.a : null, wins: st.wins.filter((w) => w.day === day) };
}
