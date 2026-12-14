/* WEEKLY COMMAND departments core (wc-depts, owner 2026-12-14 "Get this working now"). Pure functions only: no document, window, fetch or
 * storage here (tests run it in node). wcmore.js / wcgoals.js / wctasks.js draw with these; planui.js keeps the one store of tasks and plan.
 *
 * His NEW collections live in ONE key of this phone, 'ren.planner.exec' (load / save in wcmore.js, every access in try/catch):
 *   decisions   his decision log: question, options, chosen, why, review date, outcome
 *   opps        his opportunity pipeline: title, $ value, chance %, stage, next step, due
 *   dev         personal development: skills / courses / books with progress and a short log
 *   weekHabits  which habits Weekly Command shows (habit ids, at most 5; empty = the first active ones)
 *   main        the goal or project the Goals overview leads with ({ kind: 'goal' | 'project', id })
 * normExec() is the only way in (load and import): odd rows are dropped, text is clipped, every list is capped. Nothing is ever invented. */

export const EXEC_KEY = 'ren.planner.exec';
export const EXEC_KIND = 'olympus-planner-exec';
export const ALL_KIND = 'olympus-planner-all';
export const EXEC_V = 1;
export const CAPS = { decisions: 300, opps: 300, dev: 200, weekHabits: 5, options: 6, log: 50, text: 160, note: 1500 };
export const OPP_STAGES = [['idea', 'Idea'], ['lead', 'Lead'], ['talking', 'Talking'], ['proposal', 'Proposal'], ['won', 'Won'], ['lost', 'Lost']];
export const OPEN_STAGES = ['idea', 'lead', 'talking', 'proposal'];
export const DEV_KINDS = [['skill', 'Skill'], ['course', 'Course'], ['book', 'Book']];
export const DEV_STATUS = [['active', 'In progress'], ['paused', 'Paused'], ['done', 'Done']];
export const DEC_STATUS = [['open', 'Open'], ['decided', 'Decided'], ['reviewed', 'Reviewed']];

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const pad = (n) => String(n).padStart(2, '0');
export const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const clipMulti = (s, n) => String(s == null ? '' : s).replace(/\r/g, '').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '').slice(0, n);
const intIn = (v, lo, hi) => { const n = typeof v === 'string' && v.trim() !== '' ? Number(v) : v; return typeof n === 'number' && Number.isFinite(n) ? Math.max(lo, Math.min(hi, Math.round(n))) : null; };
const usdIn = (v) => { const n = typeof v === 'string' ? Number(v.replace(/[$,\s]/g, '')) : v; return typeof n === 'number' && Number.isFinite(n) && n >= 0 ? Math.min(1e9, Math.round(n * 100) / 100) : null; };
const idOk = (s) => clip(s, 40).replace(/[^\w-]/g, '');
let seq = 0;
export const newId = (pre) => `${pre}${Date.now().toString(36)}${(seq++).toString(36)}`;

/* ------------------------------------------------------------------ days (the phone's local calendar, 'YYYY-MM-DD'; weeks start Monday) */
const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
export function validDay(s) {
  if (typeof s !== 'string' || !DAY_RE.test(s)) return false;
  const [y, m, d] = s.split('-').map(Number), t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
}
const day = (s) => (validDay(s) ? s : '');
export const dayOfMs = (ms) => { const d = new Date(ms); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
export function addDays(s, n) { const [y, m, d] = s.split('-').map(Number), t = new Date(Date.UTC(y, m - 1, d + n)); return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`; }
export function daysBetween(a, b) { const [y1, m1, d1] = a.split('-').map(Number), [y2, m2, d2] = b.split('-').map(Number); return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 864e5); }
export function weekStart(s) { const [y, m, d] = s.split('-').map(Number), w = new Date(Date.UTC(y, m - 1, d)).getUTCDay(); return addDays(s, w === 0 ? -6 : 1 - w); }
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
/** 'Jan 20' / 'Jan 20, 2027' (the year only when it is not this year's) */
export function md(s, today) { if (!validDay(s)) return ''; const [y, m, d] = s.split('-').map(Number); return `${MON[m - 1]} ${d}${today && String(y) !== today.slice(0, 4) ? ', ' + y : ''}`; }
export function wmd(s) { if (!validDay(s)) return ''; const [y, m, d] = s.split('-').map(Number); return `${WD[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]}, ${MON[m - 1]} ${d}`; }
/** 'Jan 20 – Mar 31, 2025' (one year shown at the end when both are in it) */
export function range(a, b) {
  if (!validDay(a) && !validDay(b)) return '';
  if (!validDay(a)) return `until ${md(b)}, ${b.slice(0, 4)}`;
  if (!validDay(b)) return `from ${md(a)}, ${a.slice(0, 4)}`;
  return a.slice(0, 4) === b.slice(0, 4) ? `${md(a)} – ${md(b)}, ${b.slice(0, 4)}` : `${md(a)}, ${a.slice(0, 4)} – ${md(b)}, ${b.slice(0, 4)}`;
}
/** '3d' / 'today' / '2d late' : the short time-left word of a deadline */
export function left(due, today) { if (!validDay(due)) return ''; const n = daysBetween(today, due); return n === 0 ? 'today' : n > 0 ? `${n}d` : `${-n}d late`; }

/* ------------------------------------------------------------------ the store: normalizers + caps */
export function blankExec() {
  return { kind: EXEC_KIND, v: EXEC_V, decisions: [], opps: [], dev: [], weekHabits: [], main: null, updated: 0 };
}
export function normDecision(d, used) {
  if (!isObj(d) || !clip(d.q, CAPS.text)) return null;
  let id = idOk(d.id); if (!id || (used && used.has(id))) id = newId('d'); if (used) used.add(id);
  const options = arr(d.options).map((o) => clip(o, 80)).filter(Boolean).slice(0, CAPS.options);
  const chosen = clip(d.chosen, 80);
  const status = DEC_STATUS.some((s) => s[0] === d.status) ? d.status : chosen ? 'decided' : 'open';
  return { id, q: clip(d.q, CAPS.text), options, chosen, why: clipMulti(d.why, 800), review: day(d.review), decided: day(d.decided), outcome: clipMulti(d.outcome, 800),
    status: status === 'open' && chosen ? 'decided' : status, created: day(d.created) };
}
export function normOpp(o, used) {
  if (!isObj(o) || !clip(o.title, CAPS.text)) return null;
  let id = idOk(o.id); if (!id || (used && used.has(id))) id = newId('o'); if (used) used.add(id);
  return { id, title: clip(o.title, CAPS.text), value: usdIn(o.value), chance: intIn(o.chance, 0, 100), stage: OPP_STAGES.some((s) => s[0] === o.stage) ? o.stage : 'lead',
    next: clip(o.next, CAPS.text), due: day(o.due), who: clip(o.who, 80), note: clipMulti(o.note, CAPS.note), created: day(o.created), closed: day(o.closed) };
}
export function normDev(x, used) {
  if (!isObj(x) || !clip(x.title, CAPS.text)) return null;
  let id = idOk(x.id); if (!id || (used && used.has(id))) id = newId('v'); if (used) used.add(id);
  const total = usdIn(x.total), cur = usdIn(x.cur);
  const log = arr(x.log).filter((l) => isObj(l) && validDay(l.day)).slice(-CAPS.log).map((l) => ({ day: l.day, amt: num(l.amt) != null ? Math.max(-1e6, Math.min(1e6, Math.round(l.amt * 100) / 100)) : 0, note: clip(l.note, 120) }));
  return { id, kind: DEV_KINDS.some((k) => k[0] === x.kind) ? x.kind : 'skill', title: clip(x.title, CAPS.text), unit: clip(x.unit, 16), total: total || null,
    cur: cur == null ? 0 : total ? Math.min(cur, total) : cur, status: DEV_STATUS.some((s) => s[0] === x.status) ? x.status : 'active',
    note: clipMulti(x.note, CAPS.note), started: day(x.started), finished: day(x.finished), log };
}
/** any object -> the exec store. habitIds (a Set, optional) drops weekly-habit picks of habits that are gone. */
export function normExec(raw, habitIds) {
  const o = blankExec(); if (!isObj(raw)) return o;
  const uD = new Set(), uO = new Set(), uV = new Set();
  o.decisions = arr(raw.decisions).map((d) => normDecision(d, uD)).filter(Boolean).slice(-CAPS.decisions);
  o.opps = arr(raw.opps).map((x) => normOpp(x, uO)).filter(Boolean).slice(-CAPS.opps);
  o.dev = arr(raw.dev).map((x) => normDev(x, uV)).filter(Boolean).slice(-CAPS.dev);
  const wh = []; for (const x of arr(raw.weekHabits)) { const k = idOk(x); if (k && !wh.includes(k) && (!habitIds || habitIds.has(k))) wh.push(k); }
  o.weekHabits = wh.slice(0, CAPS.weekHabits);
  o.main = isObj(raw.main) && (raw.main.kind === 'goal' || raw.main.kind === 'project') && idOk(raw.main.id) ? { kind: raw.main.kind, id: idOk(raw.main.id) } : null;
  o.updated = num(raw.updated) || 0;
  return o;
}

/* ------------------------------------------------------------------ backup of EVERY planner key on this phone (Settings) */
export const PLANNER_PREFIX = 'ren.planner.';
const SKIP_KEY = (k) => /\.bad$/.test(k) || k === 'ren.planner.backup';
/** the JSON keys: each must parse, the tasks key must be a list, the plan / exec keys objects; the rest (theme, ...) are short strings */
export function keyOk(k, v) {
  if (typeof k !== 'string' || !k.startsWith(PLANNER_PREFIX) || k.length > 60 || SKIP_KEY(k) || typeof v !== 'string' || v.length > 4e6) return false;
  if (k === 'ren.planner.tasks' || k === 'ren.planner.v2' || k === EXEC_KEY) {
    try { const x = JSON.parse(v); return k === 'ren.planner.tasks' ? Array.isArray(x) : isObj(x); } catch (e) { return false; }
  }
  if (/^\s*[[{]/.test(v)) { try { JSON.parse(v); return true; } catch (e) { return false; } }
  return v.length <= 2000;
}
/** entries = [[key, raw string], ...] (what the phone holds) -> the export object */
export function exportAll(entries, nowMs) {
  const keys = {};
  for (const [k, v] of arr(entries)) if (keyOk(k, v)) keys[k] = v;
  return { kind: ALL_KIND, v: 1, exported: num(nowMs) || 0, note: 'Olympus planner: every planner key on this phone (tasks, plan, exec log). Import it on the Planner > More > Settings page.', keys };
}
/** a parsed file -> { ok, keys: { key: raw string }, n, why }. Refuses anything that is not a planner export; skips odd keys (never guesses). */
export function importAll(x) {
  if (!isObj(x)) return { ok: false, why: 'This is not an Olympus planner export.' };
  if (x.kind === 'olympus-planner' && Array.isArray(x.tasks) && isObj(x.state)) {   // the older single-file export (tasks + plan)
    return { ok: true, keys: { 'ren.planner.tasks': JSON.stringify(x.tasks), 'ren.planner.v2': JSON.stringify(x.state) }, n: 2, skipped: 0, old: true };
  }
  if (x.kind !== ALL_KIND || !isObj(x.keys)) return { ok: false, why: 'This is not an Olympus planner export.' };
  const keys = {}; let skipped = 0;
  for (const k of Object.keys(x.keys)) { if (keyOk(k, x.keys[k])) keys[k] = x.keys[k]; else skipped++; }
  const n = Object.keys(keys).length;
  return n ? { ok: true, keys, n, skipped } : { ok: false, why: 'The file holds no planner data.' };
}

/* ------------------------------------------------------------------ weekly habits: his pick, or the first active ones */
export function weekHabits(exec, habits) {
  const live = arr(habits).filter((h) => isObj(h) && !h.archived), byId = new Map(live.map((h) => [h.id, h]));
  const pick = arr(exec && exec.weekHabits).map((id) => byId.get(id)).filter(Boolean);
  return { list: pick.length ? pick.slice(0, CAPS.weekHabits) : live.slice(0, 4), chosen: pick.length > 0 };
}

/* ------------------------------------------------------------------ opportunities */
export function oppStats(opps, today) {
  const L = arr(opps), open = L.filter((o) => OPEN_STAGES.includes(o.stage)), y = String(today || '').slice(0, 4);
  const sum = (xs, f) => Math.round(xs.reduce((a, o) => a + (f(o) || 0), 0) * 100) / 100;
  const won = L.filter((o) => o.stage === 'won' && (!y || (o.closed || o.created || '').slice(0, 4) === y));
  return { open: open.length, pipeline: sum(open, (o) => o.value), weighted: sum(open, (o) => (o.value != null && o.chance != null ? (o.value * o.chance) / 100 : 0)),
    unvalued: open.filter((o) => o.value == null).length, won: won.length, wonUsd: sum(won, (o) => o.value),
    overdue: open.filter((o) => o.due && today && o.due < today).length,
    byStage: OPP_STAGES.map(([k, l]) => ({ k, l, n: L.filter((o) => o.stage === k).length })) };
}
export function sortOpps(a, b) {
  const oi = (o) => (OPEN_STAGES.includes(o.stage) ? 0 : 1);
  return oi(a) - oi(b) || (a.due || '9999').localeCompare(b.due || '9999') || (b.value || 0) - (a.value || 0) || a.title.localeCompare(b.title);
}

/* ------------------------------------------------------------------ personal development */
export function devPct(x) { return x && x.total ? Math.max(0, Math.min(100, Math.round(((x.cur || 0) / x.total) * 100))) : x && x.status === 'done' ? 100 : null; }
/** log progress: adds amt to cur (capped at total), records the day; finished when it reaches the total */
export function devLog(x, amt, note, today) {
  const a = num(Number(amt)); if (!x || a == null || a === 0) return x;
  x.cur = Math.max(0, Math.round(((x.cur || 0) + a) * 100) / 100); if (x.total) x.cur = Math.min(x.cur, x.total);
  x.log.push({ day: today, amt: a, note: clip(note, 120) }); if (x.log.length > CAPS.log) x.log.splice(0, x.log.length - CAPS.log);
  if (!x.started) x.started = today;
  if (x.total && x.cur >= x.total && x.status !== 'done') { x.status = 'done'; x.finished = today; }
  return x;
}

/* ------------------------------------------------------------------ decisions */
export function decisionsDue(decs, today) { return arr(decs).filter((d) => d.status === 'decided' && d.review && d.review <= today); }
/** the repo's Decide cards (business/decisions.json, read only) -> rows; open first, then waiting / later; answered ones counted */
const DWORD = { open: 'Open: waiting on you', waiting: 'Waiting on an outside answer', later: 'Later', yes: 'Answered: yes', no: 'Answered: no', done: 'Done', superseded: 'Replaced by a newer card' };
export function repoDecisions(json) {
  const items = arr(isObj(json) ? json.items : null).filter((i) => isObj(i) && i.id && i.question);
  const rows = items.map((i) => {
    const st = String(i.status || 'open');
    return { id: clip(i.id, 60), q: clip(i.question, 240), status: st, word: DWORD[st] || clip(st, 20), rec: clip(i.recommend, 12), usd: num(i.usd_month != null ? i.usd_month : i.impact_usd),
      added: day(i.added), why: clip(i.why, 300) };
  });
  const rank = { open: 0, waiting: 1, later: 2 };
  const live = rows.filter((r) => r.status in rank).sort((a, b) => rank[a.status] - rank[b.status] || (b.added || '').localeCompare(a.added || ''));
  return { live: live.slice(0, 40), open: rows.filter((r) => r.status === 'open').length, answered: rows.length - live.length, updated: day(isObj(json) ? json.updated : '') };
}

/* ------------------------------------------------------------------ trading payout goals from the live model (A.M of ren-live.js)
 * MFFU sim-funded accounts start at $0 (profit IS the balance). Names only (never an account id): a name that looks like an id is replaced. */
export function payoutRows(M, botName) {
  const accts = arr(isObj(M) ? M.accounts : null), out = [];
  accts.forEach((a, i) => {
    if (!isObj(a) || num(a.goal) == null) return;
    let name = String(a.name || '');
    if (a.id === 'lit') name = `${botName || 'Zlarior'} 50K eval`;
    else if (a.id === 'atlas') name = 'ATLAS funded 25K';
    else if (!name || /\d{4,}/.test(name) || name === String(a.id)) name = `Eval account ${i + 1}`;
    const profit = num(a.profit), goal = num(a.goal), toGo = num(a.toGo);
    const pct = profit != null && goal > 0 ? Math.max(0, Math.min(100, Math.round((Math.max(0, profit) / goal) * 100))) : null;
    out.push({ key: a.id === 'lit' || a.id === 'atlas' ? a.id : 'acct' + i, name: clip(name, 40), kind: a.kind === 'funded' ? 'funded' : 'eval', profit, goal, toGo, pct,
      word: a.kind === 'funded' ? (toGo > 0 ? 'to the first payout ($250 at $1,350)' : 'first payout can be requested') : toGo > 0 ? 'to pass' : 'target reached',
      room: num(a.room) });
  });
  return out;
}

/* ------------------------------------------------------------------ goals overview: the main item, its roadmap, its deadlines */
/** pick the main: his choice when it still exists and is live; else the active project with the nearest deadline; else the nearest non-vision goal */
export function pickMain(st, exec) {
  const goals = arr(st && st.goals).filter((g) => !g.archived && !g.done), projects = arr(st && st.projects).filter((p) => p.status === 'active');
  const m = exec && exec.main;
  if (m && m.kind === 'goal') { const g = goals.find((x) => x.id === m.id); if (g) return { kind: 'goal', item: g, chosen: true }; }
  if (m && m.kind === 'project') { const p = projects.find((x) => x.id === m.id); if (p) return { kind: 'project', item: p, chosen: true }; }
  const byDl = (a, b) => (a.deadline || '9999').localeCompare(b.deadline || '9999');
  const p = projects.slice().sort(byDl)[0]; if (p) return { kind: 'project', item: p, chosen: false };
  const lv = ['day', 'week', 'month', 'quarter', 'year', 'vision'];
  const g = goals.slice().sort((a, b) => (a.level === 'vision') - (b.level === 'vision') || byDl(a, b) || lv.indexOf(b.level) - lv.indexOf(a.level))[0];
  return g ? { kind: 'goal', item: g, chosen: false } : null;
}
/** milestones in date order (undated last) as numbered steps: each depends on the step before it; the first open one is 'now' */
export function roadmap(milestones, startDay) {
  const ms = arr(milestones).map((m, i) => ({ m, i })).sort((a, b) => (a.m.due || '9999').localeCompare(b.m.due || '9999') || a.i - b.i).map((x) => x.m);
  let nowSet = false, prevDue = day(startDay);
  return ms.map((m, k) => {
    const state = m.done ? 'done' : !nowSet ? ((nowSet = true), 'now') : 'next';
    const from = prevDue ? (m.due && prevDue <= m.due ? prevDue : '') : '';
    const step = { n: k + 1, id: m.id, text: m.text, from, to: m.due || '', dep: k ? ms[k - 1].text : '', done: !!m.done, state };
    if (m.due) prevDue = addDays(m.due, 1);
    return step;
  });
}
/** the next deadlines of a goal / project: open milestones + its own deadline + linked open tasks with a date (soonest first, max n) */
export function deadlines(item, tasks, today, n) {
  if (!item) return [];
  const out = [];
  for (const m of arr(item.milestones)) if (!m.done && m.due) out.push({ text: m.text, due: m.due, kind: 'milestone' });
  if (item.deadline) out.push({ text: item.name ? 'Project deadline' : 'Goal deadline', due: item.deadline, kind: 'deadline' });
  for (const t of arr(tasks)) if (!t.done && t.due) out.push({ text: t.text, due: t.due, kind: 'task', id: t.id });
  return out.sort((a, b) => a.due.localeCompare(b.due)).slice(0, n || 4).map((x) => ({ ...x, late: x.due < today }));
}

/* ------------------------------------------------------------------ analytics: only from his entries (honest when there is too little) */
/** tasks: planner tasks; st: the plan (focus, habits, habitLog); weeks: how many Monday weeks back (this one included) */
export function analytics(tasks, st, today, weeks) {
  const W = Math.max(1, Math.min(26, weeks || 8)), T = arr(tasks), S = isObj(st) ? st : {}, ws0 = weekStart(today);
  const focus = arr(S.focus).filter((f) => isObj(f) && !f.imported && num(f.start) && (f.full || f.outcome === 'done'));
  const habits = arr(S.habits).filter((h) => isObj(h) && !h.archived), log = isObj(S.habitLog) ? S.habitLog : {};
  const rows = [];
  for (let k = W - 1; k >= 0; k--) {
    const ws = addDays(ws0, -7 * k), we = addDays(ws, 6), last = we < today ? we : today;
    const done = T.filter((t) => t.done && t.doneAt && (() => { const d = dayOfMs(t.doneAt); return d >= ws && d <= we; })());
    const dated = done.filter((t) => validDay(t.due)), onTime = dated.filter((t) => dayOfMs(t.doneAt) <= t.due).length;
    const fmin = focus.filter((f) => { const d = dayOfMs(f.start); return d >= ws && d <= we; }).reduce((a, f) => a + (num(f.mins) || 0), 0);
    let hDone = 0, hWant = 0;
    for (const h of habits) {
      const from = h.created && h.created > ws ? h.created : ws; if (from > last) continue;
      let c = 0; for (let d = from; d <= last; d = addDays(d, 1)) if (log[d] && log[d][h.id]) c++;
      if (h.per === 'week') { hWant += h.target || 3; hDone += Math.min(c, h.target || 3); } else { const n = daysBetween(from, last) + 1; hWant += n; hDone += c; }
    }
    rows.push({ ws, done: done.length, dated: dated.length, onTime, onTimePct: dated.length ? Math.round((onTime / dated.length) * 100) : null, focusMin: fmin,
      habitPct: hWant ? Math.round((hDone / hWant) * 100) : null });
  }
  const tot = rows.reduce((a, r) => ({ done: a.done + r.done, dated: a.dated + r.dated, onTime: a.onTime + r.onTime, focusMin: a.focusMin + r.focusMin }), { done: 0, dated: 0, onTime: 0, focusMin: 0 });
  const active = rows.filter((r) => r.done || r.focusMin || (r.habitPct != null && r.habitPct > 0)).length;
  const firstDone = T.filter((t) => t.done && t.doneAt).reduce((a, t) => Math.min(a, t.doneAt), Infinity);
  return { rows, total: tot, onTimePct: tot.dated >= 3 ? Math.round((tot.onTime / tot.dated) * 100) : null, avgDone: Math.round((tot.done / W) * 10) / 10,
    focusHours: Math.round((tot.focusMin / 60) * 10) / 10, activeWeeks: active, enough: active >= 2, since: Number.isFinite(firstDone) ? dayOfMs(firstDone) : '' };
}
