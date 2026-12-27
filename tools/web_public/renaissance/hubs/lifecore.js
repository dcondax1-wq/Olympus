/* LIFE MAP + STREAKS, the pure part (wave 12-26, lane d-life). No DOM, no network: node runs it (tests/test_w26_d_life.mjs).
 *
 * Everything comes from THIS PHONE's own stores and stays there: ren.planner.tasks + ren.planner.v2 (plancore.js: tasks, focus, habits, goals)
 * and ren.money.v1 (fincore.js: what he typed on the Money page). The Personal page (it can carry a passcode) is never read. Nothing is sent.
 * Writes: a habit tick, its undo, and a new habit. They change that one entry in the raw store and leave every other field as it was, so a
 * planner that keeps something this file does not know loses nothing. */
import * as C from '../plancore.js?v=7';
import * as F from '../fincore.js?v=1';
export { C };

export const DAYS = 28, WIN_MIN = 10;                  // the map looks at four weeks; a "best hours" sentence needs at least 10 finished things
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const parse = (s) => { try { return s ? JSON.parse(s) : null; } catch (e) { return null; } };
const sum = (a) => a.reduce((x, y) => x + y, 0);
export const plural = (n, one, many) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many || one + 's'}`;

/** what the phone holds, cleaned by the planner's and the Money page's own rules. S = localStorage or a stand-in */
export function read(S) {
  const get = (k) => { try { return S ? S.getItem(k) : null; } catch (e) { return null; } };
  const t = parse(get(C.TASKS_KEY)), st = C.normState(parse(get(C.KEY)));
  return { tasks: C.normTasks(Array.isArray(t) ? t : []), st, fin: F.clean(parse(get(F.KEY))) };
}
const local = (ms) => { const d = new Date(ms); return { day: C.dayOf(d), h: d.getHours() + d.getMinutes() / 60 }; };

/* ------------------------------------------------------------------ LIFE MAP */
/** the best two hours of the day by finished things: { from, k, n } (a tie: the earlier one), null under WIN_MIN */
export function bestHours(items) {
  if (items.length < WIN_MIN) return null;
  let b = null; for (let h = 0; h < 24; h++) { const k = items.filter((x) => { const d = (x.h - h + 24) % 24; return d < 2; }).length; if (!b || k > b.k) b = { from: h, k }; }
  return { ...b, n: items.length };
}
export const hourWord = (h) => { const x = ((h % 24) + 24) % 24; return `${x % 12 || 12}\u00a0${x < 12 ? 'AM' : 'PM'}`; };

export function lifeMap(D, nowMs) {
  const now = new Date(nowMs), today = C.dayOf(now), from = C.addDays(today, 1 - DAYS), before = C.addDays(from, -DAYS), { tasks, st, fin } = D;
  /* time: what was finished, and focus that ran, at the hour it happened */
  const things = [];
  for (const t of tasks) if (t.done && t.doneAt && t.doneAt <= nowMs) { const at = local(t.doneAt); things.push({ kind: 'task', ...at, min: t.actual || t.est || 0, goal: t.goal, text: t.text }); }
  for (const f of st.focus) if (!f.imported && f.mins > 0 && f.start <= nowMs) { const at = local(f.start), t = tasks.find((x) => x.id === f.task); things.push({ kind: 'focus', ...at, min: f.mins, goal: t ? t.goal : '', text: f.title || 'Focus' }); }
  const inW = (x) => x.day >= from && x.day <= today, items = things.filter(inW).map((x) => ({ ...x, ago: C.daysBetween(x.day, today) })), prev = things.filter((x) => x.day >= before && x.day < from);
  const done = items.filter((x) => x.kind === 'task').length, focusMin = sum(items.filter((x) => x.kind === 'focus').map((x) => x.min));
  const time = { items, done, donePrev: prev.filter((x) => x.kind === 'task').length, focusMin, focusPrev: sum(prev.filter((x) => x.kind === 'focus').map((x) => x.min)), best: bestHours(items), openToday: tasks.filter((t) => C.isToday(t, today) || C.isOverdue(t, today)).length,
    doneToday: things.filter((x) => x.kind === 'task' && x.day === today).length };
  /* habits: 28 lamps each. A weekly habit has no "missed" day, only days it was done */
  const habits = st.habits.filter((h) => !h.archived).map((h) => {
    const s = C.habitStats(h, st.habitLog, today), start = h.created || firstTick(h, st.habitLog) || today, lamps = [];
    for (let k = DAYS - 1; k >= 0; k--) { const d = C.addDays(today, -k); lamps.push({ d, on: !!(st.habitLog[d] && st.habitLog[d][h.id]), before: d < start }); }
    const live = lamps.filter((x) => !x.before && (x.d !== today || x.on)), on = lamps.filter((x) => x.on).length;
    const can = h.per === 'week' ? Math.max(1, Math.round((live.length / 7) * h.target)) : live.length;
    return { id: h.id, name: h.name, per: h.per, target: h.target, lamps, on, can, rate: live.length >= 7 ? Math.min(1, on / can) : null, today: s.today, run: s.streak, label: s.label };
  });
  /* money: only what he typed on this phone, by month; the 3D shows shares of the biggest month, never an amount */
  const M = F.months(null, fin, nowMs / 1000, 6), any = M.some((m) => m.entered), top = Math.max(1, ...M.map((m) => Math.max(m.allIn, m.allOut)));
  const money = { any, months: M.map((m) => ({ ym: m.ym, label: m.label, in: m.allIn, out: m.allOut, net: m.net, entered: m.entered, a: m.allIn / top, b: m.allOut / top })),
    saving: fin.goals.map((g) => ({ id: g.id, name: g.label, saved: g.saved, target: g.target, p: Math.max(0, Math.min(1, g.saved / g.target)) })) };
  money.empty = !any && !money.saving.length;
  /* goals: how far, and whether anything finished in these four weeks belongs to them */
  const live = st.goals.filter((g) => !g.archived), ctx = { tasks, goals: live, fin: fin.goals, paid: null, accts: {} };
  const goals = live.map((g) => {
    const p = C.goalProgress(g, ctx), fam = familyOf(g.id, live), work = items.filter((x) => x.goal && fam.has(x.goal)).length;
    const next = tasks.filter((t) => !t.done && fam.has(t.goal)).sort(C.sortTasks)[0];
    return { id: g.id, name: g.title, pct: p.pct, how: p.text, done: g.done || p.pct === 100, work, money: g.metric === 'money', next: g.next || (next ? next.text : ''), deadline: g.deadline, late: !!g.deadline && g.deadline < today && !g.done, left: g.deadline ? C.daysBetween(today, g.deadline) : null, pace: C.goalPace(g, p.pct, today) };
  }).sort((a, b) => Number(a.done) - Number(b.done) || (a.deadline || '9999').localeCompare(b.deadline || '9999') || a.name.localeCompare(b.name));
  const empty = !tasks.length && !things.length && !habits.length && money.empty && !goals.length;
  const map = { today, from, time, habits, money, goals, empty }; map.say = findings(map); return map;
}
/** a goal and everything under it (a parent that points in a circle is fine) */
export function familyOf(id, goals) { const s = new Set([id]); let grew = true; while (grew) { grew = false; for (const g of goals) if (s.has(g.parent) && !s.has(g.id)) { s.add(g.id); grew = true; } } return s; }
function firstTick(h, log) { return Object.keys(log).filter((d) => log[d][h.id]).sort()[0] || ''; }

/** what stands out, in a fixed order of use: [{ area, text }]. Counts only, no advice dressed as fact, no amount of money */
export function findings(m) {
  const out = [], open = m.goals.filter((g) => !g.done), still = open.filter((g) => !g.work), T = m.time;
  if (m.empty) return [{ area: 'all', text: 'The map is dark. Each thing you do lights one lamp.' }];
  if (open.length && still.length) {
    const g = still[0];
    out.push({ area: 'goals', text: still.length === open.length ? (open.length === 1 ? `Nothing finished in 4 weeks is tied to “${g.name}”.` : `None of your ${open.length} goals has finished work tied to it in 4 weeks.`)
      : `${open.length - still.length} of ${open.length} goals moved in 4 weeks. “${g.name}” did not.` });
  } else if (open.length) out.push({ area: 'goals', text: open.length === 1 ? `“${open[0].name}” moved: ${plural(open[0].work, 'thing')} finished for it in 4 weeks.` : `All ${open.length} goals moved in the last 4 weeks.` });
  if (T.best) out.push({ area: 'time', text: `${T.best.k} of ${T.best.n} finished things landed between ${hourWord(T.best.from)} and ${hourWord(T.best.from + 2)}.` });
  if (T.donePrev >= 5 || T.done >= 5) { const d = T.done - T.donePrev; out.push({ area: 'time', text: T.donePrev ? `${plural(T.done, 'task')} finished in 4 weeks, ${d === 0 ? 'the same as' : `${Math.abs(d)} ${d > 0 ? 'more' : 'fewer'} than`} the 4 weeks before.` : `${plural(T.done, 'task')} finished in 4 weeks.` }); }
  else if (T.items.length && !T.best) out.push({ area: 'time', text: `${plural(T.items.length, 'thing')} finished so far. At ${WIN_MIN} your best hours show.` });
  const R = m.habits.filter((h) => h.rate != null).sort((a, b) => b.rate - a.rate);
  if (R.length > 1 && R[0].rate > R[R.length - 1].rate) { const a = R[0], b = R[R.length - 1]; out.push({ area: 'habits', text: `${a.name} holds best: ${a.on} of ${a.can}. ${b.name} slips most: ${b.on} of ${b.can}.` }); }
  else if (R.length) out.push({ area: 'habits', text: `${R[0].name}: ${R[0].on} of ${R[0].can} in 4 weeks.` });
  else if (m.habits.length) out.push({ area: 'habits', text: `${plural(m.habits.length, 'habit')} started. After a week the map shows how they hold.` });
  if (!m.money.empty) { const n = m.money.months.filter((x) => x.entered).length, full = m.money.saving.filter((g) => g.p >= 1).length; out.push({ area: 'money', text: m.money.saving.length === 1 ? `“${m.money.saving[0].name}” is ${Math.round(100 * m.money.saving[0].p)}% saved.` : m.money.saving.length ? `${plural(m.money.saving.length, 'savings goal')}, ${full ? full + ' full' : 'the closest at ' + Math.round(100 * Math.max(...m.money.saving.map((g) => g.p))) + '%'}.` : `${plural(n, 'month')} of money written down.` }); }
  if (!out.length) out.push({ area: 'time', text: T.openToday ? `${plural(T.openToday, 'thing')} open today. Finish one and its lamp comes on.` : 'Finish one thing and its lamp comes on.' });
  return out;
}

/* ------------------------------------------------------------------ STREAKS: the planner's own rule, one missed day is forgiven, two end the run
 * A run = { from, to, days: [1 | 0 ...] (0 = a forgiven miss), n (days done) }. A weekly habit counts weeks that reached their number. */
export const RULE = 'One missed day is forgiven. Two in a row end the run.';
export function runsOf(on, first, today) {
  const out = []; let cur = null, gap = 0;
  const end = () => { if (cur) { while (cur.days.length && !cur.days[cur.days.length - 1]) { cur.days.pop(); cur.to = C.addDays(cur.to, -1); } out.push(cur); } cur = null; };
  for (let d = first; d <= today; d = C.addDays(d, 1)) {
    if (on(d)) { if (!cur) cur = { from: d, to: d, days: [], n: 0 }; cur.days.push(1); cur.to = d; cur.n++; gap = 0; }
    else if (cur && d !== today) { if (++gap >= 2) { end(); gap = 0; } else { cur.days.push(0); cur.to = d; } }
  }
  const open = !!cur; end(); return { runs: out, now: open ? out[out.length - 1] : null };
}
export function weekRuns(on, first, today, target) {
  const out = [], mon = C.weekStart(today); let cur = null; const end = () => { if (cur) out.push(cur); cur = null; };
  for (let w = C.weekStart(first); w <= mon; w = C.addDays(w, 7)) {
    let c = 0; for (let k = 0; k < 7; k++) if (on(C.addDays(w, k))) c++;
    if (c >= target) { if (!cur) cur = { from: w, to: w, days: [], n: 0 }; cur.days.push(1); cur.to = w; cur.n++; } else if (w !== mon) end();
  }
  const open = !!cur; end(); return { runs: out, now: open ? out[out.length - 1] : null };
}
const WDS = ['Sundays', 'Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays', 'Saturdays'];
/** which weekday slips: needs 6 of each weekday and a gap of a quarter; else '' */
export function slips(on, first, today) {
  const n = Array(7).fill(0), k = Array(7).fill(0); for (let d = first; d < today; d = C.addDays(d, 1)) { const w = C.dow(d); n[w]++; if (on(d)) k[w]++; }
  if (Math.min(...n) < 6) return ''; const p = n.map((x, i) => k[i] / x), lo = p.indexOf(Math.min(...p)), hi = p.indexOf(Math.max(...p));
  return p[hi] - p[lo] < 0.25 ? '' : `${WDS[lo]} slip most: ${k[lo]} of ${n[lo]}. ${WDS[hi]} hold best: ${k[hi]} of ${n[hi]}.`;
}
export function streaks(D, nowMs) {
  const today = C.dayOf(new Date(nowMs)), { tasks, st } = D, log = st.habitLog, yd = C.addDays(today, -1), list = [];
  const make = (base, on, first, per, target) => {
    const f = first && first <= today ? first : today, r = per === 'week' ? weekRuns(on, f, today, target) : runsOf(on, f, today), best = r.runs.reduce((a, x) => Math.max(a, x.n), 0), run = r.now ? r.now.n : 0;
    let week = 0; for (let d = C.weekStart(today); d <= today; d = C.addDays(d, 1)) if (on(d)) week++;
    const last = []; for (let k = 34; k >= 0; k--) { const d = C.addDays(today, -k); last.push({ d, on: on(d), before: d < f }); }
    list.push({ ...base, per, target, run, best, now: r.now, past: r.runs.filter((x) => x !== r.now).slice(-8), today: on(today), yest: on(yd), next: nextMark(run, per), week, last, first: f, total: r.runs.reduce((a, x) => a + x.n, 0),
      risk: per === 'day' && run > 0 && !on(today) && !on(yd), slip: per === 'day' ? slips(on, C.daysBetween(f, today) > 180 ? C.addDays(today, -180) : f, today) : '' });
  };
  for (const h of st.habits) if (!h.archived) { const on = (d) => !!(log[d] && log[d][h.id]), ft = firstTick(h, log); make({ id: h.id, name: h.name, own: true }, on, h.created && ft ? (h.created < ft ? h.created : ft) : h.created || ft, h.per, h.target); }
  /* two crystals that grow by themselves: nothing to tick */
  const td = new Set(tasks.filter((t) => t.done && t.doneAt && t.doneAt <= nowMs).map((t) => local(t.doneAt).day)), fd = new Set(st.focus.filter((f) => !f.imported && f.mins >= 10 && f.start <= nowMs).map((f) => local(f.start).day));
  if (td.size) make({ id: '_done', name: 'Finished something', own: false, line: 'Grows by itself on every day you finish a task.' }, (d) => td.has(d), [...td].sort()[0], 'day', 7);
  if (fd.size) make({ id: '_focus', name: 'Deep focus', own: false, line: 'Grows by itself on every day with 10 minutes of focus.' }, (d) => fd.has(d), [...fd].sort()[0], 'day', 7);
  list.sort((a, b) => b.run - a.run || b.best - a.best || a.name.localeCompare(b.name));
  const own = list.filter((x) => x.own), due = own.filter((x) => x.per === 'day' || x.today || x.week < x.target), out = { today, list, own: own.length, due: due.length, done: own.filter((x) => x.today).length, empty: !own.length };
  out.say = sayStreaks(out); return out;
}
/** the next mark of a run: 7, 14, 30, 60, 100 days and then every 100; weeks: 4, 8, 12, 26, 52, then every 52 */
export function nextMark(run, per) { const M = per === 'week' ? [4, 8, 12, 26, 52] : [7, 14, 30, 60, 100], step = per === 'week' ? 52 : 100; return M.find((m) => m > run) || (Math.floor(run / step) + 1) * step; }
const unit = (h, n) => plural(n, h.per === 'week' ? 'week' : 'day');
export function sayStreaks(s) {
  if (s.empty && !s.list.length) return 'Nothing grows here yet. Plant one habit and it becomes a crystal.';
  if (s.empty) return `${s.list[0].name} grows by itself: ${unit(s.list[0], s.list[0].run || s.list[0].best)}${s.list[0].run ? ' now' : ' at its longest'}. Plant a habit of your own beside it.`;
  const risk = s.list.filter((x) => x.own && x.risk).sort((a, b) => b.run - a.run)[0]; if (risk) return `${risk.name} missed yesterday. Do it today and the ${risk.run}-day run lives.`;
  const top = s.list.find((x) => x.own); if (!top.run) return top.best ? `No run is open. Your longest was ${top.name}: ${unit(top, top.best)}.` : 'Planted. The first tick grows the first layer.';
  return top.run >= top.best && top.run > 1 ? `${top.name} is at its longest ever: ${unit(top, top.run)}.` : `${top.name} leads with ${unit(top, top.run)}${top.best > top.run ? `, ${top.best - top.run} short of its best` : ''}.`;
}

/* ------------------------------------------------------------------ writes: one entry in the raw store, the rest untouched */
function edit(S, nowMs, fn) {
  let txt; try { txt = S.getItem(C.KEY); } catch (e) { return false; }
  let raw = null; if (txt) { try { raw = JSON.parse(txt); } catch (e) { return false; } if (!isObj(raw)) return false; }   // a store it cannot read is never written over
  raw = raw || C.blank(); if (fn(raw) === false) return false; raw.updated = nowMs;
  try { S.setItem(C.KEY, JSON.stringify(raw)); return true; } catch (e) { return false; }
}
/** ago = 0 today, 1 yesterday (a tick he forgot); nothing older is written from here */
export function tick(S, id, on, nowMs, ago) {
  const day = C.addDays(C.dayOf(new Date(nowMs)), ago === 1 ? -1 : 0);
  return edit(S, nowMs, (raw) => {
    if (!(Array.isArray(raw.habits) ? raw.habits : []).some((h) => h && h.id === id)) return false;
    if (!isObj(raw.habitLog)) raw.habitLog = {}; const d = isObj(raw.habitLog[day]) ? raw.habitLog[day] : (raw.habitLog[day] = {});
    if (on) d[id] = 1; else { delete d[id]; if (!Object.keys(d).length) delete raw.habitLog[day]; } return true;
  });
}
/** a new habit; '' when it was not saved (no name, full, already there, storage refused) */
export function plant(S, name, per, target, nowMs) {
  const nm = C.clip(name, 80); let id = ''; if (!nm) return '';
  const ok = edit(S, nowMs, (raw) => {
    if (!Array.isArray(raw.habits)) raw.habits = []; const live = raw.habits.filter((h) => h && !h.archived);
    if (raw.habits.length >= C.MAX.habits || live.some((h) => C.clip(h.name, 80).toLowerCase() === nm.toLowerCase())) return false;
    id = C.newId('h'); raw.habits.push({ id, name: nm, per: per === 'week' ? 'week' : 'day', target: per === 'week' ? Math.min(7, Math.max(1, Math.round(target) || 3)) : 7, created: C.dayOf(new Date(nowMs)), archived: false }); return true;
  });
  return ok ? id : '';
}

/* ------------------------------------------------------------------ the example: made up, says so on the page, never written to the phone */
export function example(nowMs) {
  const today = C.dayOf(new Date(nowMs)); let s = 7; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const H = [['Gym', 'day', 0.86], ['Read 20 minutes', 'day', 0.95], ['Bed by 11', 'day', 0.62], ['Plan tomorrow', 'day', 0.9], ['Call family', 'week', 0.3]], habitLog = {}, habits = H.map(([name, per], i) => ({ id: 'xh' + i, name, per, target: per === 'week' ? 2 : 7, created: C.addDays(today, -74 + i * 6) }));
  for (let k = 74; k >= 0; k--) { const d = C.addDays(today, -k), x = {}; H.forEach((h, i) => { if (d >= habits[i].created && rnd() < h[2]) x['xh' + i] = 1; }); if (k === 0) { delete x.xh0; delete x.xh2; } if (Object.keys(x).length) habitLog[d] = x; }
  const goals = [['Run a half marathon', 46], ['Read 24 books', 71], ['Launch the side project', 28], ['Learn to cook 10 meals', 60], ['Take a real holiday', 8]].map(([title, pct], i) => ({ id: 'xg' + i, title, level: 'year', metric: 'manual', pct, created: C.addDays(today, -60), deadline: C.addDays(today, 40 + i * 30) }));
  const tasks = [], focus = [], [y, m, d0] = today.split('-').map(Number), at = (ago, h) => Math.min(nowMs - 6e4, new Date(y, m - 1, d0 - ago, Math.floor(h), Math.floor((h % 1) * 60)).getTime()), hrs = [9, 9.6, 10.4, 11, 14, 15.5, 18, 20.2, 21];
  for (let i = 0; i < 74; i++) { const ago = Math.floor(rnd() * 28), h = hrs[Math.floor(rnd() * (rnd() < 0.5 ? 4 : 9))] + rnd() * 0.8; tasks.push({ id: 'xt' + i, text: 'Example task', done: true, doneAt: at(ago, h), goal: rnd() < 0.5 ? 'xg' + Math.floor(rnd() * 4) : '', est: 30 }); if (rnd() < 0.36) focus.push({ id: 'xf' + i, start: at(ago, h - 0.7), end: at(ago, h), mins: 25 + 25 * Math.floor(rnd() * 3), full: true, title: 'Focus' }); }
  const ms = F.monthsBack(today.slice(0, 7), 6), income = [], spend = []; ms.forEach((ym, i) => { income.push({ id: 'xi' + i, date: ym, src: 'job', label: 'Example', usd: 2000 + 260 * i + Math.round(rnd() * 300) }); spend.push({ id: 'xs' + i, date: ym, scope: 'personal', label: 'Example', usd: 1500 + Math.round(rnd() * 700) }); });
  return { tasks: C.normTasks(tasks), st: C.normState({ habits, habitLog, goals, focus }), fin: F.clean({ income, spend, goals: [{ id: 'xm0', label: 'Rainy day', target: 3000, saved: 1900 }, { id: 'xm1', label: 'Trip', target: 1500, saved: 450 }] }) };
}
