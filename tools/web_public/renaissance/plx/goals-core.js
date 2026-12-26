/* GOALS, the pure half of plx/goals.js (wave 12-26, lane p-goals): the road of a goal, its real number, the pace it needs, a forecast that says what it
 * rests on, the next step, and what each month, week and day of it holds. No DOM, no storage, no network: tests/test_w26_p-goals.mjs imports it.
 * C is the planner's own plancore.js, handed in. X = { tasks, goals, projects, fin, paid, accts, links, log, money, day } and is only ever read. */
export const MIN_STEPS = 3, MIN_DAYS = 14;   // less than this and no forecast is given: it says why instead
const DAY = 864e5, arr = (x) => (Array.isArray(x) ? x : []), num = (v) => typeof v === 'number' && Number.isFinite(v);
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
export const usd = (v) => (v < 0 ? '-' : '') + '$' + Math.round(Math.abs(v)).toLocaleString('en-US');
export const INCOME = [['all', 'All income you entered'], ['mercury', 'Website and agency income'], ['biz', 'Other business income'], ['job', 'Job income'], ['other', 'Other income']];
const ONE = { clients: 'client', customers: 'customer', calls: 'call', proposals: 'proposal', sites: 'site', websites: 'website', books: 'book', posts: 'post', sessions: 'session', workouts: 'workout', pages: 'page', leads: 'lead', deals: 'deal', sales: 'sale', steps: 'step', hours: 'hour', days: 'day', miles: 'mile', runs: 'run' };
const LV = ['vision', 'year', 'quarter', 'month', 'week', 'day'];
export const lvOf = (g) => LV.indexOf(g.level);

/** 'Save $3,000' -> { usd: true, n: 3000 } · 'First 5 website clients' -> { usd: false, n: 5 } · '$5,000 a month' -> per: 'month' */
export function readTarget(text) {
  const s = String(text || ''), m = /\$\s?(\d[\d,]*(?:\.\d+)?)\s*([km])?\b/i.exec(s), up = (n, k) => n * (/k/i.test(k || '') ? 1e3 : /m/i.test(k || '') ? 1e6 : 1);
  if (m) { const n = up(Number(m[1].replace(/,/g, '')), m[2]); return n > 0 ? { usd: true, n, per: /(\b(a|per|each|every)\s+|\/\s?)mo(nth)?\b|monthly/i.test(s) ? 'month' : 'total' } : null; }
  if (/\b(a|per|each|every)\s+(day|week|month)\b/i.test(s)) return null;   // a rhythm ('4 times a week') is not a count to reach
  const k = /(?:^|\s)(\d{1,3}(?:,\d{3})+|\d{1,6})(?=\s+[a-z])/i.exec(s); if (!k) return null;
  const n = Number(k[1].replace(/,/g, '')); if (n < 2 || (n >= 1900 && n <= 2100)) return null;
  const w = s.slice(k.index + k[0].length).trim().toLowerCase().split(/\s+/), u = w.slice(0, 3).find((x) => ONE[x]) || '';
  return { usd: false, n, unit: u };
}

/** the goal and everything under it, plus the projects that serve them */
export function family(g, X) {
  const ids = new Set([g.id]); let n = -1;
  while (n !== ids.size) { n = ids.size; for (const x of X.goals) if (x.parent && ids.has(x.parent) && !x.archived) ids.add(x.id); }
  return { ids, projects: arr(X.projects).filter((p) => p.goal && ids.has(p.goal) && p.status !== 'archived') };
}
export function tasksOf(g, X, own) {
  const F = own ? { ids: new Set([g.id]), projects: [] } : family(g, X), ps = new Set(F.projects.map((p) => p.id)), said = String(g.next || '').trim().toLowerCase();
  return X.tasks.filter((t) => (t.goal && F.ids.has(t.goal)) || (t.project && ps.has(t.project)) || (said && !t.done && t.text.trim().toLowerCase() === said));
}

/* ------------------------------------------------------------------ where it stands: one shape for every kind of measure */
/** income he entered in Money: [{ day, usd }] of one kind; a row with only a month counts on its first day */
export const incomeRows = (money, src) => arr(money && money.income).filter((r) => r && num(r.usd) && r.date && (src === 'all' || !src || r.src === src)).map((r) => ({ day: r.date.length === 7 ? r.date + '-01' : r.date, usd: r.usd })).sort((a, b) => a.day.localeCompare(b.day));
export function months(rows, day, n) {
  const out = []; let [y, m] = day.split('-').map(Number);
  for (let i = 0; i < n; i++) { const ym = `${y}-${String(m).padStart(2, '0')}`; out.unshift({ ym, usd: rows.filter((r) => r.day.startsWith(ym) && r.day <= day).reduce((a, r) => a + r.usd, 0), n: rows.filter((r) => r.day.startsWith(ym) && r.day <= day).length }); if (!--m) { m = 12; y--; } }
  return out;
}
/** { pct, cur, goal, usd, unit, text, from (where the number comes from), live (it moves by itself), can: what is missing } */
export function measure(g, X, C) {
  const L = (X.links || {})[g.id];
  if (L && L.k === 'income' && !g.done) {
    const goal = num(L.goal) && L.goal > 0 ? L.goal : g.goal, rows = incomeRows(X.money, L.src), name = (INCOME.find((s) => s[0] === L.src) || INCOME[0])[1].toLowerCase();
    if (!goal) return { pct: null, cur: null, goal: null, usd: true, unit: '', text: 'Set a target $', from: '', live: true, per: L.per };
    if (!rows.length) return { pct: null, cur: null, goal, usd: true, unit: '', text: `Not known yet: no ${name} entered in Money`, from: '', live: true, per: L.per, need: 'money' };
    if (L.per === 'month') { const M = months(rows, X.day, 7), now = M[M.length - 1], full = M.slice(0, -1), best = full.concat(now).reduce((a, x) => (x.usd > a.usd ? x : a)); return { pct: pctOf(best.usd, goal), cur: best.usd, goal, usd: true, unit: 'a month', text: `Best month so far ${usd(best.usd)} (${C.MON[Number(best.ym.slice(5)) - 1]}), this month ${usd(now.usd)}`, from: `${name}, as you entered it in Money`, live: true, per: 'month', months: M }; }
    const from = L.from || g.created || '', cur = rows.filter((r) => r.day >= from && r.day <= X.day).reduce((a, r) => a + r.usd, 0);
    return { pct: pctOf(cur, goal), cur, goal, usd: true, unit: '', text: `${usd(cur)} of ${usd(goal)}`, from: `${name} you entered in Money${from ? ' since ' + C.dayShort(from) : ''}`, live: true, per: 'total' };
  }
  const p = C.goalProgress(g, X), o = { pct: p.pct, cur: null, goal: null, usd: false, unit: '', text: p.text, from: '', live: false };
  if (g.done) return o;
  if (g.metric === 'number' && num(g.goal) && g.goal > 0) { o.cur = g.cur || 0; o.goal = g.goal; o.usd = /^\$|dollar|usd/i.test(g.unit); o.unit = o.usd ? '' : g.unit; o.text = o.usd ? `${usd(o.cur)} of ${usd(o.goal)}` : p.text; o.from = 'the number you keep up to date'; o.hand = true; }
  else if (g.metric === 'money') { const f = arr(X.fin).find((x) => x.id === g.fin); if (f) { o.cur = f.saved || 0; o.goal = f.target; o.usd = o.live = true; o.text = `${usd(o.cur)} of ${usd(o.goal)}`; o.from = `the savings goal "${f.label}" in Money`; } }
  else if (g.metric === 'payouts' && num(X.paid)) { o.live = o.usd = o.bots = true; o.from = 'real payouts received'; if (g.goal) { o.cur = X.paid; o.goal = g.goal; o.text = `${usd(o.cur)} of ${usd(o.goal)}`; } }
  else if (/^acct:/.test(g.metric)) { const a = (X.accts || {})[g.metric.slice(5)]; if (a && num(a.profit) && a.goal) { o.cur = Math.max(0, a.profit); o.goal = a.goal; o.usd = o.live = o.sim = o.bots = true; o.text = `${usd(o.cur)} of ${usd(o.goal)}, simulated`; o.from = 'the PC report. Simulated account profit, not cash'; } }
  else if (g.metric === 'manual') { o.cur = g.pct; o.goal = 100; o.unit = '%'; o.text = `${g.pct}%`; o.from = 'the percent you set'; o.hand = true; }
  else if (p.src === 'tasks') { const L2 = X.tasks.filter((t) => t.goal === g.id); o.cur = L2.filter((t) => t.done).length; o.goal = L2.length; o.unit = 'steps'; o.text = `${o.cur} of ${plural(o.goal, 'step')} done`; o.from = 'the tasks linked to it'; o.live = true; }
  else if (p.src === 'milestones') { o.cur = g.milestones.filter((m) => m.done).length; o.goal = g.milestones.length; o.unit = 'milestones'; o.text = `${o.cur} of ${plural(o.goal, 'milestone')}`; o.from = 'the milestones you tick'; o.live = true; }
  else if (p.src === 'kids') { o.cur = p.pct; o.goal = 100; o.unit = '%'; o.text = `${p.pct}%, the ${p.text}`; o.from = 'the goals under it'; o.live = true; }
  if (o.pct == null) o.text = 'Nothing counts for it yet';
  return o;
}
const pctOf = (a, b) => (b > 0 ? Math.max(0, Math.min(100, Math.round((a / b) * 100))) : null);

/* ------------------------------------------------------------------ what happened when: only days that are really known */
/** steps of growth [{ day, add }] + what they are; since = the first day the record covers */
export function history(g, X, C, m) {
  const own = X.tasks.filter((t) => t.goal === g.id), L = (X.links || {})[g.id], dayOf = (ms) => C.dayOf(new Date(ms));
  if (L && L.k === 'income' && L.per !== 'month') { const from = L.from || g.created || '', R = incomeRows(X.money, L.src).filter((r) => r.day >= from && r.day <= X.day); return { steps: R.map((r) => ({ day: r.day, add: r.usd })), since: from || (R[0] && R[0].day) || '', what: 'income entry', many: 'income entries' }; }
  if (m.unit === 'steps') { const D = own.filter((t) => t.done && t.doneAt > 1.5e12), first = own.map((t) => t.created || t.doneAt).filter((x) => x > 1.5e12).sort((a, b) => a - b)[0]; return { steps: D.map((t) => ({ day: dayOf(t.doneAt), add: 1 })).sort((a, b) => a.day.localeCompare(b.day)), since: g.created || (first ? dayOf(first) : ''), what: 'finished step', many: 'finished steps' }; }
  const R = arr((X.log || {})[g.id]).filter((r) => Array.isArray(r) && C.validDay(r[0]) && num(r[1])), out = [];
  for (let i = 1; i < R.length; i++) if (R[i][1] !== R[i - 1][1]) out.push({ day: R[i][0], add: R[i][1] - R[i - 1][1] });
  return { steps: out, since: R.length ? R[0][0] : '', what: 'change', many: 'changes', seen: true };
}
/** the readings kept on the phone for measures without dates of their own; the same object back when nothing moved */
export function record(log, rows, day) {
  let out = log;
  for (const [id, v] of rows) {
    if (!num(v)) continue; const L = arr(out[id]), last = L[L.length - 1]; if (last && last[1] === v) continue;
    if (out === log) out = { ...log };
    out[id] = (last && last[0] === day && L.length > 1 ? L.slice(0, -1) : L).concat([[day, v]]).slice(-80);
    const N = out[id]; if (N.length > 1 && N[N.length - 1][1] === N[N.length - 2][1]) N.pop();   // up and down again on one day: nothing happened
  }
  return out;
}

/* ------------------------------------------------------------------ the road: 0 = its first day, 100 = the finish */
export function road(g, X, C) {
  const m = measure(g, X, C), end = g.deadline, T = X.day; let start = g.created;
  if (!start) { const t = X.tasks.filter((x) => x.goal === g.id && x.created > 1.5e12).map((x) => C.dayOf(new Date(x.created))).sort()[0], r = arr((X.log || {})[g.id])[0]; start = [t, r && r[0]].filter((x) => x && x <= T).sort()[0] || ''; }
  const guess = !start; if (!start) start = T; if (end && start >= end) start = C.addDays(end, -7) < T ? C.addDays(end, -7) : T;
  const len = end ? Math.max(1, C.daysBetween(start, end)) : 0, at = (d) => (len ? Math.max(0, Math.min(100, (C.daysBetween(start, d) / len) * 100)) : null), left = end ? C.daysBetween(T, end) : null;
  const gates = []; if (len) { let d = C.addMonths(start.slice(0, 7) + '-01', 1); while (d < end && gates.length < 60) { gates.push({ day: d, at: at(d) }); d = C.addMonths(d, 1); } }
  return { m, start, guess, end, len, left, time: end ? at(T) : null, pct: m.pct, at, gates, stops: g.milestones.map((x) => ({ id: x.id, text: x.text, day: x.due, done: x.done, at: x.due && len ? at(x.due) : null })) };
}
/** ahead / with / behind the calendar in plain words. Straight line from the first day to the finish: a plan, not a forecast */
export function pace(R) {
  if (R.m.bots && R.pct < 100) return null;   // trading money is shown, never pushed: no 'behind', no 'so much a week', no forecast
  if (R.pct == null) return null; if (R.pct >= 100) return { tone: 'green', word: 'There', text: 'Everything counted is done.' };
  if (R.time == null) return { tone: '', word: 'No date', text: 'Give it a date and the road shows if you are on time.' };
  if (R.left < 0) return { tone: 'red', word: `${plural(-R.left, 'day')} late`, text: `The date passed with ${R.pct}% done.` };
  if (R.guess || C0(R) < 3) return { tone: '', word: 'Just started', text: 'Pace shows after its first few days.' };
  const d = Math.round(R.pct - R.time);
  if (d >= 5) return { tone: 'green', word: 'Ahead', text: `${R.pct}% done, ${Math.round(R.time)}% of the time used.` };
  if (d > -8) return { tone: 'green', word: 'On time', text: `${R.pct}% done, ${Math.round(R.time)}% of the time used.` };
  return { tone: 'amber', word: 'Behind', text: `${R.pct}% done, ${Math.round(R.time)}% of the time used.` };
}
const C0 = (R) => (R.len * R.time) / 100;
const one = (m, n) => (n === 1 && ONE[m.unit] ? ONE[m.unit] : m.unit);
export const amount = (m, v) => (m.usd ? usd(v) + (m.per === 'month' ? ' a month' : '') : m.unit === '%' ? Math.round(v) + '%' : `${(Math.round(v * 10) / 10).toLocaleString('en-US')}${m.unit ? ' ' + one(m, v) : ''}`);
/** what it takes from today: 'About 1 client every 3 weeks from today' */
export function needed(R) {
  const m = R.m; if (m.bots || m.cur == null || !m.goal || R.left == null || R.left <= 0 || m.cur >= m.goal || m.per === 'month') return null;
  const rest = m.goal - m.cur, w = R.left / 7, per = rest / w;
  if (w < 1.5) return { rest, per, text: `${amount(m, rest)} to go in ${plural(R.left, 'day')}` };
  if (m.usd || m.unit === '%') return { rest, per, text: m.usd ? `About ${usd(Math.ceil(per))} a week gets you there` : `About ${per < 1 ? Math.round(per * 10) / 10 : Math.round(per)}% a week gets you there` };
  if (per >= 0.95) return { rest, per, text: `About ${amount(m, Math.max(1, Math.ceil(per - 0.05)))} a week gets you there` };
  const every = Math.max(1, Math.floor(1 / per + 0.05)); return { rest, per, text: `About ${amount(m, 1)} ${every === 1 ? 'a week' : `every ${every} weeks`} gets you there` };
}
/** 'what if I do this much a week' : { min, max, step, start, land(v) -> { day, ok } }; plain division, no promise */
export function whatIf(R, X, C) {
  const m = R.m; if (m.cur == null || !m.goal || m.cur >= m.goal || m.per === 'month' || m.bots) return null;
  if ((m.unit === 'steps' || m.unit === 'milestones') && m.goal - m.cur < 4) return null;   // a handful of steps: the list says more than a slider
  const rest = m.goal - m.cur, need = R.left > 6 ? rest / (R.left / 7) : rest / 12, nice = m.usd || m.unit === '%' ? [1, 5, 10, 25, 50, 100, 250, 500, 1000, 5000] : [0.125, 0.25, 0.5, 1, 2, 5, 10, 25, 50, 100], step = nice.reduce((a, v) => (v <= Math.max(need / 4, nice[0]) ? v : a), nice[0]);
  const max = Math.min(rest, step * Math.max(6, Math.ceil((need * 2.5) / step))), start = Math.min(max, Math.max(step, Math.ceil(need / step) * step));
  return max <= step ? null : { min: step, max: Math.ceil(max / step) * step, step, start, land: (v) => { const day = C.addDays(X.day, Math.ceil((rest / v) * 7)); return { day, ok: !R.end || day <= R.end }; } };
}
/** the forecast: only from dated steps. { ok, from, to (days), tone, text, why } or { ok: false, why } */
export function forecast(g, R, X, C) {
  const m = R.m, T = X.day; if (m.bots || m.pct == null || m.cur == null || m.pct >= 100) return null;
  if (m.per === 'month') {
    const F = m.months.slice(0, -1), i = F.findIndex((x) => x.n), full = i < 0 ? [] : F.slice(i);
    if (full.length < 3) return { ok: false, why: `Too early for a forecast: ${plural(full.length, 'full month')} of income entered, it takes 3.` };
    const up = (full[full.length - 1].usd - full[0].usd) / (full.length - 1), lastM = full[full.length - 1].usd;
    if (up <= 0) return { ok: false, why: `No forecast: your last ${full.length} full months are not growing.` };
    const k = Math.ceil((m.goal - lastM) / up); if (k > 60) return { ok: false, why: `At the growth of your last ${full.length} full months it is more than 5 years away.` };
    const d = C.addMonths(T.slice(0, 7) + '-01', Math.max(0, k - 1)), late = R.end && d > R.end, same = R.end && d.slice(0, 7) === R.end.slice(0, 7);
    return { ok: true, from: d, to: d, tone: late ? 'amber' : 'green', text: `${C.MONL[Number(d.slice(5, 7)) - 1]} ${d.slice(0, 4)}`, verdict: !R.end ? '' : same ? 'close to your date' : late ? 'after your date' : 'before your date', why: `Estimate: your last ${full.length} full months grew by about ${usd(up)} each.` };
  }
  const H = history(g, X, C, m), n = H.steps.filter((s) => s.add > 0).length, since = H.since || T, span = C.daysBetween(since, T);
  const have = `${n} ${n === 1 ? H.what : H.many}${H.since ? ` in ${plural(Math.max(1, span), 'day')}` : ''}`;
  if (n < MIN_STEPS || span < MIN_DAYS) return { ok: false, n, span, why: `Too early for a forecast: ${have}. It takes ${MIN_STEPS} over ${MIN_DAYS} days.${H.seen && n < MIN_STEPS ? ' This phone keeps the record from now on.' : ''}` };
  const sum = (from) => H.steps.filter((s) => s.day > from).reduce((a, s) => a + s.add, 0), all = H.steps.reduce((a, s) => a + s.add, 0) / span, rest = m.goal - m.cur, cut = C.addDays(T, -28), four = span >= 42 ? sum(cut) / 28 : null;
  if (all <= 0) return { ok: false, n, span, why: 'No forecast: the number has not grown over the days this phone knows.' };
  if (four != null && four <= 0) return { ok: false, still: true, n, span, why: `No forecast: nothing moved in the last 4 weeks (before that, ${have}).` };
  const land = (r) => Math.min(3650, Math.ceil(rest / r)), ds = [land(all), four != null ? land(four) : null].filter((x) => x != null);
  /* few steps = a wide answer: one step more or less in the same days */
  if (n < 12) { ds.push(land(all * (1 + 1 / n)), land(all * (1 - 1 / n))); }
  const a = C.addDays(T, Math.min(...ds)), b = C.addDays(T, Math.max(...ds)); if (Math.min(...ds) >= 1825) return { ok: false, n, span, why: `At your pace so far (${have}) it is more than 5 years away.` };
  const tone = !R.end ? '' : b <= R.end ? 'green' : a > R.end ? 'amber' : '', verdict = !R.end ? '' : b <= R.end ? 'before your date' : a > R.end ? 'after your date' : 'close to your date';
  return { ok: true, from: a, to: b, n, span, tone, verdict, text: span2(a, b, T, C), why: `Estimate from ${have}.` };
}
const md = (d, T, C) => { const s = `${C.MON[Number(d.slice(5, 7)) - 1]} ${Number(d.slice(8))}`; return d.slice(0, 4) === T.slice(0, 4) || Math.abs(C.daysBetween(T, d)) < 300 ? s : `${C.MON[Number(d.slice(5, 7)) - 1]} ${d.slice(0, 4)}`; };
export const dayMd = md;
function span2(a, b, T, C) { const x = md(a, T, C), y = md(b, T, C); return x === y ? x : `${x} to ${y}`; }

/* ------------------------------------------------------------------ the next step: always one answer */
/** { kind: 'task' | 'words' | 'milestone' | 'none', text, id, why, today } */
export function nextStep(g, X, C) {
  const T = X.day, by = new Map(X.tasks.map((t) => [t.id, t])), open = tasksOf(g, X).filter((t) => !t.done && t.status !== 'waiting' && t.status !== 'someday' && !C.blockers(t, by).length);
  open.sort((a, b) => C.score(b, T) - C.score(a, T) || C.sortTasks(a, b));
  const t = open[0];
  if (t) return { kind: 'task', id: t.id, text: t.text, today: C.isToday(t, T) || C.isOverdue(t, T), late: C.isOverdue(t, T), why: C.isOverdue(t, T) ? `Was due ${C.dayShort(t.due)}` : t.due ? `${C.dayWord(t.due, T)}${t.time ? ' ' + C.fmtTime(t.time) : ''}` : t.status === 'today' || t.top === T ? 'Today' : 'No day yet', est: t.est || 0 };
  if (g.next) return { kind: 'words', text: g.next, why: 'Written on the goal, not on your list yet' };
  const F = family(g, X), kid = X.goals.filter((x) => F.ids.has(x.id) && x.id !== g.id && !x.done && x.next).sort((a, b) => lvOf(b) - lvOf(a) || (a.deadline || '9999').localeCompare(b.deadline || '9999'))[0];
  if (kid) return { kind: 'words', goal: kid.id, text: kid.next, why: `From "${kid.title}", not on your list yet` };
  const ms = X.goals.filter((x) => F.ids.has(x.id)).flatMap((x) => x.milestones.filter((m) => !m.done).map((m) => ({ ...m, goal: x.id }))).sort((a, b) => (a.due || '9999').localeCompare(b.due || '9999'))[0];
  if (ms) return { kind: 'milestone', id: ms.id, goal: ms.goal, text: ms.text, why: ms.due ? `Milestone, ${C.dayWord(ms.due, T)}` : 'Milestone without a date' };
  const w = X.tasks.find((x) => x.goal === g.id && !x.done && x.status === 'waiting');
  return { kind: 'none', text: w ? `Waiting: ${w.text}` : 'No next step yet', why: w ? 'What can you do meanwhile?' : 'One small thing you can do this week' };
}

/* ------------------------------------------------------------------ the goals that get a road, the main one first */
export function roads(X, C, main) {
  const live = X.goals.filter((g) => !g.done && !g.archived), ids = new Map(live.map((g) => [g.id, g]));
  const big = live.filter((g) => lvOf(g) >= 1 && lvOf(g) <= 3), small = live.filter((g) => lvOf(g) > 3);
  const covered = (g) => { let p = g.parent, n = 0; while (p && ids.has(p) && n++ < 8) { const q = ids.get(p); if (lvOf(q) >= 1 && lvOf(q) <= 3) return true; p = q.parent; } return false; };
  const list = big.concat(small.filter((g) => !covered(g))); if (!list.length) list.push(...live.filter((g) => lvOf(g) === 0));
  const mainG = main && ids.get(main) && list.includes(ids.get(main)) ? main : '';
  list.sort((a, b) => (b.id === mainG) - (a.id === mainG) || (a.deadline || '9999').localeCompare(b.deadline || '9999') || lvOf(b) - lvOf(a) || a.title.localeCompare(b.title));
  return { list, vision: live.filter((g) => lvOf(g) === 0), main: mainG };
}

/** all dated goals on one calendar, from this month to the last date (13 months at most): { months: [{ day, at }], today, rows: [{ g, to, open, stops }] } */
export function calendar(list, X, C) {
  const T = X.day, L = list.filter((g) => g.deadline && g.deadline >= T); if (L.length < 2) return null;
  const a = T.slice(0, 7) + '-01', cap = C.addMonths(a, 13); let b = C.addMonths(L.reduce((m, g) => (g.deadline > m ? g.deadline : m), T).slice(0, 7) + '-01', 1); if (b > cap) b = cap; if (b < C.addMonths(a, 3)) b = C.addMonths(a, 3);
  const len = C.daysBetween(a, b), at = (d) => Math.max(0, Math.min(100, (C.daysBetween(a, d) / len) * 100)), months = []; for (let d = a; d < b; d = C.addMonths(d, 1)) months.push({ day: d, at: at(d) });
  return { months, today: at(T), rows: L.slice().sort((x, y) => x.deadline.localeCompare(y.deadline)).slice(0, 12).map((g) => ({ g, to: at(g.deadline), open: g.deadline >= b, stops: g.milestones.filter((m) => m.due && m.due >= a && m.due < b).map((m) => ({ at: at(m.due), done: m.done })) })) };
}

/* ------------------------------------------------------------------ goal -> months -> weeks -> today */
/** rungs from today to the finish: { key, title, sub, items: [{ kind, id, goal, text, day, done, late }], mark } ; mark = the number to stand at by then (straight line) */
export function ladder(g, X, C, R0) {
  const R = R0 || road(g, X, C), T = X.day, F = family(g, X), out = [], we = C.addDays(C.weekStart(T), 6), all = [];
  for (const t of tasksOf(g, X)) { if (t.done) { if (t.doneAt && C.dayOf(new Date(t.doneAt)) === T) all.push({ kind: 'task', id: t.id, text: t.text, day: T, done: true }); continue; } if (t.status === 'someday') continue; const now = C.isToday(t, T) || C.isOverdue(t, T); all.push({ kind: 'task', id: t.id, text: t.text, day: now ? T : t.due || '', late: C.isOverdue(t, T), wait: t.status === 'waiting' }); }
  for (const x of X.goals) if (F.ids.has(x.id) && !x.archived) { if (x.id !== g.id && !x.done) all.push({ kind: 'goal', id: x.id, level: x.level, text: x.title, day: x.deadline, late: !!x.deadline && x.deadline < T }); for (const m of x.milestones) if (!m.done || (m.due && m.due >= T)) all.push({ kind: 'milestone', id: m.id, goal: x.id, text: m.text, day: m.due, done: m.done, late: !m.done && !!m.due && m.due < T }); }
  for (const p of F.projects) for (const m of p.milestones) if (!m.done) all.push({ kind: 'pm', id: p.id, text: m.text, of: p.name, day: m.due, late: !!m.due && m.due < T });
  all.sort((a, b) => (a.done === true) - (b.done === true) || (a.day || '9999').localeCompare(b.day || '9999') || { goal: 0, milestone: 1, pm: 1, task: 2 }[a.kind] - { goal: 0, milestone: 1, pm: 1, task: 2 }[b.kind]);
  const m = R.m, canMark = m.cur != null && m.goal > m.cur && R.left > 0 && m.per !== 'month' && !m.bots, mark = (d) => { if (!canMark || d >= R.end) return null; const v = m.cur + ((m.goal - m.cur) * C.daysBetween(T, d)) / R.left; return m.usd || m.unit === '%' ? Math.round(v) : Math.floor(v + 0.02); };
  const inn = (a, b) => all.filter((x) => x.day && x.day >= a && x.day <= b), last = R.end && R.end >= T ? R.end : all.reduce((a, x) => (x.day > a ? x.day : a), T);
  const late = all.filter((x) => x.day && x.day < T && !x.done && x.kind !== 'task');
  out.push({ key: 'today', title: 'Today', sub: C.dayShort(T), items: late.concat(inn(T, T)) });
  if (we > T) out.push({ key: 'week', title: 'This week', sub: `to ${C.dayShort(we)}`, items: inn(C.addDays(T, 1), we), mark: mark(we) });
  let a = C.addDays(we, 1), me = C.addDays(C.addMonths(T.slice(0, 7) + '-01', 1), -1), n = 0;
  if (we >= me) me = C.addDays(C.addMonths(a.slice(0, 7) + '-01', 1), -1);
  while (a <= last && n++ < 40) { const it = inn(a, me), y = me.slice(0, 4) !== T.slice(0, 4) ? ' ' + me.slice(0, 4) : ''; out.push({ key: me.slice(0, 7), title: me.slice(0, 7) === T.slice(0, 7) ? 'Rest of the month' : C.MONL[Number(me.slice(5, 7)) - 1] + y, sub: '', items: it, mark: mark(me) }); a = C.addDays(me, 1); me = C.addDays(C.addMonths(a.slice(0, 7) + '-01', 1), -1); }
  const none = all.filter((x) => !x.day && !x.done); if (none.length) out.push({ key: 'open', title: 'No day yet', sub: '', items: none });
  if (R.end) out.push({ key: 'end', title: C.dayShort(R.end) + (R.end.slice(0, 4) !== T.slice(0, 4) ? ', ' + R.end.slice(0, 4) : ''), sub: R.left < 0 ? `${plural(-R.left, 'day')} ago` : R.left === 0 ? 'Today' : `${plural(R.left, 'day')} from today`, items: [], end: true, text: g.title });
  return out;
}
/** month ends between now and the finish, with the number to stand at: the offer behind "Cut it into months" */
export function cut(g, X, C, R0) {
  const R = R0 || road(g, X, C); if (!R.end || R.left < 14) return [];
  const out = [], m = R.m; let e = C.addDays(C.addMonths(X.day.slice(0, 7) + '-01', 1), -1); if (C.daysBetween(X.day, e) < 7) e = C.addDays(C.addMonths(C.addDays(e, 1), 1), -1);
  while (e < R.end && out.length < 12) { const v = m.cur != null && m.goal > m.cur && m.unit !== 'steps' && m.unit !== 'milestones' && m.per !== 'month' && !m.bots ? m.cur + ((m.goal - m.cur) * C.daysBetween(X.day, e)) / R.left : null; const r = v == null ? null : m.usd ? Math.round(v / (m.goal >= 1000 ? 50 : 5)) * (m.goal >= 1000 ? 50 : 5) : Math.round(v); out.push({ day: e, text: r != null && r > m.cur && (!out.length || out[out.length - 1].v !== r) ? `Reach ${amount(m, r)}` : '', v: r }); e = C.addDays(C.addMonths(C.addDays(e, 1), 1), -1); }
  return out;
}
export { DAY };
