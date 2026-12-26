/* DATA hubs, business / planner / money (lane d-biz, 2026-12-25): the figures. No DOM and no network here: collect() is handed a reader of
 * this phone's storage and the site's public files, everything else is a pure function (tests/test_d_biz.py runs them in node).
 *
 * READ ONLY (their owners' own cleaners are used, so a damaged save can never break a hub):
 *   ren.planner.tasks / ren.planner.v2 (plancore.js) · ren.money.v1 (fincore.js) · agency.crm.v1 (agencycore.js) · agency.calls.v1 (callcore.js)
 *   agency.offers.v1 (offerscore.js) · argo.goals.v1 (argocore.js) · journal.v1 (journalcore.js) · ren.personal.v1 (bills only; locked = not read)
 * WRITTEN BY THESE HUBS, and nothing else: intel.biz.v1 (what he types in the hubs' own forms; export / import below).
 * Kinds of number: yours (he typed it) · recorded (an app wrote it down as it happened) · estimate (worked out from assumptions, shown). */
import * as P from '../../../plancore.js?v=7';
import * as F from '../../../fincore.js?v=1';
import * as CRM from '../../../../agency/agencycore.js';
import * as CALL from '../../../../agency/callcore.js';
import * as OFF from '../../../../agency/offers/offerscore.js?v=2';
import * as ARGO from '../../../../argo/argocore.js';
import { SCHEMA, AREAS } from './schema.js';

export { P, F, CRM, CALL, OFF, SCHEMA, AREAS };
export const KEY = 'intel.biz.v1', BAD = 'intel.biz.v1.bad', KIND = 'olympus-intel-entries';
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const parse = (t) => { try { return t ? JSON.parse(t) : null; } catch (e) { return null; } };
export const sum = (a, f) => a.reduce((s, x) => s + (f ? f(x) : x), 0);
export const round = (v, d = 0) => { const k = 10 ** d; return Math.round(v * k) / k; };
export const same = (a, b) => String(a || '').trim().toLowerCase() === String(b || '').trim().toLowerCase();
export const ym = (d) => String(d || '').slice(0, 7);
export const mean = (a) => (a.length ? sum(a) / a.length : null);

/* ------------------------------------------------------------------ his own entries */
export function blankOwn() { const o = { kind: KIND, v: 1, set: {} }; for (const k of Object.keys(SCHEMA)) o[k] = []; return o; }
let seq = 0;
export const newId = () => `i${Date.now().toString(36)}${(seq++).toString(36)}`;
function field(f, v) {
  if (v == null || v === '') return f.t === 'usd' || f.t === 'int' || f.t === 'pct' ? null : '';
  switch (f.t) {
    case 'day': return P.validDay(String(v)) ? String(v) : '';
    case 'time': return P.hmOk(String(v)) ? String(v) : '';
    case 'usd': case 'int': case 'pct': {
      const n = Number(String(v).replace(/[$,%\s]/g, '')); if (!Number.isFinite(n) || n < 0) return null;
      const hi = f.t === 'pct' ? 100 : f.max || 1e9; return f.t === 'usd' ? Math.min(hi, round(n, 2)) : Math.min(hi, Math.round(n));
    }
    case 'pick': return f.o.some((o) => o[0] === String(v)) ? String(v) : '';
    case 'url': { const s = P.clip(v, 300); return /^https?:\/\/[^\s"'<>\\]+$/i.test(s) ? s : ''; }
    case 'long': return String(v).replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '').trim().slice(0, 1500);
    default: return P.clip(v, 160);
  }
}
/** one entry in its schema's shape, or null when a needed field is missing (never guessed) */
export function normEntry(kind, raw) {
  const sc = SCHEMA[kind]; if (!sc || !isObj(raw)) return null;
  const o = { id: String(raw.id || '').replace(/[^\w-]/g, '').slice(0, 40) || newId(), at: Number.isFinite(raw.at) ? raw.at : 0 };
  for (const f of sc.f) { o[f.k] = field(f, raw[f.k]); if (f.need && (o[f.k] === '' || o[f.k] == null)) return null; }
  return o;
}
export function cleanOwn(raw) {
  const o = blankOwn(); if (!isObj(raw)) return o;
  for (const k of Object.keys(SCHEMA)) { const seen = new Set(); o[k] = arr(raw[k]).map((e) => normEntry(k, e)).filter((e) => e && !seen.has(e.id) && seen.add(e.id)).slice(-3000); }
  if (isObj(raw.set)) for (const k of Object.keys(raw.set).slice(0, 80)) if (/^[\w.-]{1,40}$/.test(k) && Number.isFinite(raw.set[k])) o.set[k] = raw.set[k];
  return o;
}
export const nOwn = (o) => sum(Object.keys(SCHEMA), (k) => o[k].length);
export const exportOwn = (o, day) => JSON.stringify({ ...cleanOwn(o), exported: day }, null, 1);
/** adds what is new and keeps the newer copy of an entry that is on both sides; never removes anything */
export function importOwn(text, into) {
  const x = parse(text); if (!isObj(x) || x.kind !== KIND) return { ok: false, error: 'This is not an export from these hubs. Nothing was changed.' };
  const a = cleanOwn(into), b = cleanOwn(x); let added = 0, updated = 0;
  for (const k of Object.keys(SCHEMA)) { const by = new Map(a[k].map((e) => [e.id, e])); for (const e of b[k]) { const c = by.get(e.id); if (!c) { by.set(e.id, e); added++; } else if (e.at > c.at) { by.set(e.id, e); updated++; } } a[k] = [...by.values()]; }
  a.set = { ...b.set, ...a.set };
  return { ok: true, own: a, added, updated };
}

/* ------------------------------------------------------------------ everything these hubs read, once */
export function collect(get, nowMs, files) {
  const g = (k) => { try { return get(k); } catch (e) { return null; } }, X = files || {}, now = new Date(nowMs), today = P.dayOf(now);
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const tasks = P.normTasks(parse(g(P.TASKS_KEY))), plan = P.normState(parse(g(P.KEY))), money = F.clean(parse(g(F.KEY)));
  const crm = CRM.normState(parse(g('agency.crm.v1'))), calls = CALL.loadState(g(CALL.KEY)), offers = OFF.normState(parse(g('agency.offers.v1')));
  const argo = ARGO.normGoals(parse(g('argo.goals.v1'))), jr = parse(g('journal.v1')), pr = parse(g('ren.personal.v1'));
  const locked = !pr && !!g('ren.personal.lock');
  const bills = arr(isObj(pr) && pr.bills).filter((b) => isObj(b) && P.clip(b.name, 40) && P.validDay(b.due)).map((b) => ({ name: P.clip(b.name, 40), usd: Math.max(0, Number(b.amount) || 0), due: b.due, every: ['month', 'year', 'week', 'once'].includes(b.every) ? b.every : 'month', cat: P.clip(b.cat, 24) || 'Other' }));
  const S = { now: nowMs, today, nowMin, tasks, plan, money, crm, calls, offers, argo, locked, bills, own: cleanOwn(parse(g(KEY))),
    journal: isObj(jr) && isObj(jr.entries) ? Object.values(jr.entries).filter(isObj) : [], files: X, truth: X.truth || null, leadsFile: X.leads || null, town: X.town || null, offersData: OFF.normData(X.offers), roi: X.roi || null, todo: X.todo || null };
  S.has = { planner: tasks.length + plan.events.length + plan.projects.length + plan.goals.length > 0, money: money.income.length + money.spend.length + money.recur.length > 0,
    crm: Object.keys(crm.leads).length > 0, calls: calls.log.length > 0, offers: offers.clients.length + offers.invoices.length > 0 };
  S.months = F.months(S.truth, money, nowMs / 1000, 12);
  S.set = (k, d) => (Number.isFinite(S.own.set[k]) ? S.own.set[k] : d);
  return S;
}
const inR = (d, R) => !!d && (!R || ((!R.from || d >= R.from) && (!R.to || d <= R.to)));
export const within = inR;
export const localDay = (ms) => P.dayOf(new Date(ms));

/* ------------------------------------------------------------------ the agency */
/** invoices from the Offers page and from these hubs, one list (the same client + amount + due day on both sides counts once) */
export function invoices(S) {
  const out = S.offers.invoices.map((i) => ({ ...i, from: 'Offers page' })), key = (i) => [i.client.toLowerCase(), i.amount, i.due].join('|'), seen = new Set(out.map(key));
  for (const i of S.own.invoices) { const k = key({ ...i, amount: Math.round(i.amount) }); if (seen.has(k)) continue; out.push({ ...i, from: 'this hub' }); }
  return out.map((i) => ({ ...i, late: !i.paid && i.due && i.due < S.today ? P.daysBetween(i.due, S.today) : 0 })).sort((a, b) => (b.due || b.made || '').localeCompare(a.due || a.made || ''));
}
export function clients(S) {
  const names = new Map((S.leadsFile ? S.leadsFile.leads : []).map((l) => [l.id, l.name])), by = new Map();
  const put = (name) => { const k = name.toLowerCase(); if (!by.has(k)) by.set(k, { key: k, name, monthly: 0, start: '', active: true, ended: '', paid: '', from: [], evidence: [] }); return by.get(k); };
  for (const c of S.offers.clients) { const x = put(c.name); Object.assign(x, { monthly: c.monthly, start: c.start, paid: c.paid, active: c.active, note: c.note }); x.from.push('Offers page'); if (c.active) x.nextDue = OFF.nextDue(c); }
  for (const [id, e] of Object.entries(S.crm.leads)) if (e.stage === 'won') { const nm = names.get(id) || 'Lead ' + id, had = by.has(nm.toLowerCase()), x = put(nm); if (!had) { x.monthly = e.monthly || 0; x.start = e.won || ''; } x.from.push('Agency CRM'); if (e.last_call) x.lastCall = e.last_call; }
  const inv = invoices(S); for (const i of inv) if (!by.has(i.client.toLowerCase())) { const x = put(i.client); x.from.push('an invoice'); x.project = true; x.start = i.made || i.due || ''; }
  for (const t of S.own.touches) if (t.client && !by.has(t.client.toLowerCase())) { const x = put(t.client); x.from.push('a client note'); x.project = true; }
  for (const x of by.values()) {
    x.invoices = inv.filter((i) => same(i.client, x.name)); x.collected = sum(x.invoices.filter((i) => i.paid), (i) => i.amount); x.open = sum(x.invoices.filter((i) => !i.paid), (i) => i.amount);
    x.touches = S.own.touches.filter((t) => same(t.client, x.name)).sort((a, b) => b.day.localeCompare(a.day));
    const left = x.touches.find((t) => t.kind === 'left'); if (left) { x.active = false; x.ended = left.day; }
    x.time = S.own.time.filter((t) => same(t.client, x.name)); x.mins = sum(x.time, (t) => t.mins); x.costs = sum(S.own.costs.filter((c) => same(c.client, x.name)), (c) => c.amount);
    const nm = x.name.toLowerCase(), pj = S.plan.projects.filter((p) => p.name.toLowerCase().includes(nm)), pid = new Set(pj.map((p) => p.id));
    x.projects = pj; x.tasks = S.tasks.filter((t) => pid.has(t.project) || (nm.length > 3 && t.text.toLowerCase().includes(nm)));
    x.last = [x.touches[0] && x.touches[0].day, x.lastCall, x.time.map((t) => t.day).sort().pop()].filter(Boolean).sort().pop() || '';
    if (!x.active) continue;
    const E = x.evidence, late = x.invoices.filter((i) => i.late), od = x.tasks.filter((t) => P.isOverdue(t, S.today)), issue = x.touches.find((t) => t.kind === 'issue'), ok = x.touches.find((t) => t.kind === 'happy' || t.kind === 'renewed');
    if (x.nextDue && x.nextDue < S.today) E.push({ w: 3, t: `The monthly payment due ${P.dayShort(x.nextDue)} is not marked paid (${P.daysBetween(x.nextDue, S.today)} days)`, s: 'Offers page' });
    for (const i of late.slice(0, 2)) E.push({ w: 3, t: `An invoice for ${F.money(i.amount)} is ${i.late} days late`, s: i.from });
    if (od.length) E.push({ w: 2, t: `${od.length} task${od.length > 1 ? 's' : ''} for them ${od.length > 1 ? 'are' : 'is'} overdue`, s: 'Planner' });
    if (issue && (!ok || ok.day < issue.day)) E.push({ w: 2, t: `You noted an issue on ${P.dayShort(issue.day)}: ${issue.text}`, s: 'your client note' });
    if (x.last && P.daysBetween(x.last, S.today) > 21) E.push({ w: 1, t: `No contact written down for ${P.daysBetween(x.last, S.today)} days`, s: 'notes, calls and time log' });
  }
  return [...by.values()].map((x) => ({ ...x, need: sum(x.evidence, (e) => e.w) })).sort((a, b) => (b.active - a.active) || (b.need - a.need) || (b.monthly - a.monthly) || a.name.localeCompare(b.name));
}
/** agency money that came in, by month. One source a month, never two added: Money's agency entries when that month has any, else paid invoices. */
export function agencyMonths(S, n = 12) {
  const inv = invoices(S);
  return S.months.slice(-n).map((m) => {
    const fromMoney = sum(S.money.income.filter((i) => ym(i.date) === m.ym && i.src === 'mercury'), (i) => i.usd), fromInv = sum(inv.filter((i) => ym(i.paid) === m.ym), (i) => i.amount);
    return { ym: m.ym, label: m.label, partial: m.partial, usd: fromMoney || fromInv, from: fromMoney ? 'Money' : fromInv ? 'invoices' : '', other: fromMoney && fromInv ? fromInv : 0, cost: round(m.bizSpend + m.subs, 2) };
  });
}
export const mrrOf = (cs) => sum(cs.filter((c) => c.active), (c) => c.monthly);
const STEP = { new: 0, demo: 1, contacted: 2, callback: 3, won: 4 };
/** the pipeline: the CRM's stages, the call copilot's leads, and his typed deals. Each lead sits in one place. */
export function pipeline(S) {
  const St = [['lead', 'Leads'], ['talk', 'Talked'], ['call', 'Call booked'], ['prop', 'Proposal'], ['won', 'Won'], ['lost', 'Lost']], rows = Object.fromEntries(St.map(([k, l]) => [k, { k, label: l, n: 0, usd: 0, items: [] }]));
  const add = (k, it) => { const r = rows[k]; r.n++; r.usd += it.usd || 0; r.items.push(it); };
  const nm = new Map((S.leadsFile ? S.leadsFile.leads : []).map((l) => [l.id, l.name])), pk = S.leadsFile ? S.leadsFile.packages : CRM.DEFAULT_PACKAGES;
  for (const [id, e] of Object.entries(S.crm.leads)) {
    if (!e.stage || e.stage === 'dnc') continue; const p = pk.find((x) => x.id === e.package) || pk[0], usd = (e.price ?? p.setup) + 12 * (e.monthly ?? p.monthly);
    add({ new: 'lead', demo: 'lead', contacted: 'talk', callback: 'call', won: 'won', lost: 'lost' }[e.stage], { name: nm.get(id) || 'Lead ' + id, usd, est: e.price == null, due: e.callback || '', from: 'Agency CRM', src: 'lead list' });
  }
  for (const L of S.calls.leads) { const k = { calling: 'lead', callback: 'call', interested: 'talk', notinterested: 'lost', demo: 'call', won: 'won', lost: 'lost' }[L.stage]; if (k && !S.crm.leads[L.id]) add(k, { name: P.clip(L.name, 80), usd: 0, due: L.callbackAt || L.demoAt ? localDay(L.callbackAt || L.demoAt) : '', from: 'Call copilot', src: 'cold call' }); }
  for (const d of S.own.deals) add(d.stage || 'lead', { id: d.id, name: d.name, usd: d.value || 0, due: d.next || '', from: 'typed here', src: d.source || 'not said', own: d });
  const list = St.map(([k]) => rows[k]), reach = ['lead', 'talk', 'call', 'prop', 'won'].map((k, i, a) => sum(a.slice(i), (x) => rows[x].n));
  let neck = null; for (let i = 1; i < 5; i++) if (reach[i - 1] >= 5) { const r = reach[i] / reach[i - 1]; if (!neck || r < neck.r) neck = { r, from: St[i - 1][1], to: St[i][1], a: reach[i - 1], b: reach[i] }; }
  const all = list.flatMap((r) => r.items.map((i) => ({ ...i, stage: r.k }))), by = {};
  for (const i of all) { const s = by[i.src] || (by[i.src] = { src: i.src, n: 0, won: 0, usd: 0 }); s.n++; if (i.stage === 'won') { s.won++; s.usd += i.usd; } }
  return { list, reach, neck, all, open: sum(list.slice(0, 4), (r) => r.usd), nOpen: sum(list.slice(0, 4), (r) => r.n), sources: Object.values(by).sort((a, b) => b.won - a.won || b.n - a.n) };
}
export const callFunnel = (S, R) => CALL.funnel(S.calls.log, R && R.from ? new Date(R.from + 'T00:00').getTime() : 0, R && R.to ? new Date(R.to + 'T00:00').getTime() + 864e5 : S.now + 1);
/** 95% range of a rate (Wilson): 3 of 10 is '11 to 60%', so a small sample looks small */
export function wilson(k, n) { if (!n) return null; const z = 1.96, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, w = (z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d; return { p, lo: Math.max(0, c - w), hi: Math.min(1, c + w), n, k }; }
export function campaign(c) { const d = (a, b) => (a != null && b ? a / b : null); return { ctr: d(c.clicks, c.impr), cpc: d(c.spend, c.clicks), cpa: d(c.spend, c.conv), roas: d(c.revenue, c.spend) }; }

/* ------------------------------------------------------------------ time and work */
/** recorded time: his log and the planner's finished focus sessions (a session inside a logged stretch the same day is not counted twice) */
export function recorded(S, R) {
  const out = S.own.time.filter((t) => inR(t.day, R)).map((t) => ({ day: t.day, start: P.toMin(t.start), mins: t.mins, area: t.area || 'other', what: t.what, client: t.client, from: 'time log', id: t.id }));
  const by = P.byIdMap(S.tasks), D2A = { trading: 'trading', mercury: 'client', business: 'business', money: 'business', work: 'job', personal: 'personal', fitness: 'personal' };
  for (const f of S.plan.focus) {
    if (!f.mins || f.imported) continue; const day = f.day || localDay(f.start), d = new Date(f.start), st = d.getHours() * 60 + d.getMinutes(); if (!inR(day, R)) continue;
    if (out.some((t) => t.from === 'time log' && t.day === day && t.start != null && st >= t.start && st < t.start + t.mins)) continue;
    const tk = by.get(f.task); out.push({ day, start: st, mins: f.mins, area: (tk && D2A[tk.dept]) || 'other', what: f.title || f.objective || 'Focus session', client: '', from: 'focus timer', focus: true, full: f.full, distr: f.distractions.length });
  }
  return out.sort((a, b) => b.day.localeCompare(a.day) || (b.start || 0) - (a.start || 0));
}
const CAL2A = { work: 'job', business: 'business', personal: 'personal', fitness: 'personal', trading: 'trading', appointments: 'personal', meetings: 'meetings', focus: 'deep', research: 'research', travel: 'personal', breaks: '', sleep: '' };
export function plannedTime(S, R) { return P.expand(S.plan.events, R.from, R.to).filter((e) => e.start && e.end && CAL2A[e.cal]).map((e) => ({ day: e.occ, start: P.toMin(e.start), mins: P.toMin(e.end) - P.toMin(e.start), area: CAL2A[e.cal], what: e.title })); }
export const byArea = (rows) => AREAS.map(([k, l]) => ({ k, label: l, mins: sum(rows.filter((r) => r.area === k), (r) => r.mins) })).filter((r) => r.mins).sort((a, b) => b.mins - a.mins);
export function conflicts(S, day) {
  const e = P.expand(S.plan.events, day, day).filter((x) => x.start && x.end && x.cal !== 'sleep'), out = [];
  for (let i = 0; i < e.length; i++) for (let j = i + 1; j < e.length; j++) if (e[j].start < e[i].end) out.push([e[i], e[j]]);
  return out;
}
/** each coming day: work due that day (his estimate, else the planner's default length) against the free hours, capped by the hours he says he can work */
export function workload(S, n = 14) {
  const cap = S.set('dayHours', 6) * 60, w = P.dayWindow(S.plan.prefs), out = [];
  for (let i = 0; i < n; i++) {
    const day = P.addDays(S.today, i), busy = P.busyOn(day, S.plan, []);
    const from = i ? w.wake : Math.max(w.wake, S.nowMin), slots = P.freeSlots(busy, from, w.sleep), free = sum(slots, (s) => s[1] - s[0]);
    const due = S.tasks.filter((t) => !t.done && t.status !== 'someday' && (t.block ? t.block.day === day : t.due === day || (!i && P.isOverdue(t, S.today)) || (!i && !t.due && t.status === 'today')));
    const need = sum(due, (t) => t.est || S.plan.prefs.defEst), can = Math.min(cap, free);
    out.push({ day, need, free, can, slots, tasks: due, guessed: due.filter((t) => !t.est).length, events: P.expand(S.plan.events, day, day).length, over: need > can, ratio: can ? need / can : need ? 9 : 0 });
  }
  return out;
}
export const doneIn = (S, R) => S.tasks.filter((t) => t.done && t.doneAt && inR(localDay(t.doneAt), R));
/** planned against actual minutes, only on tasks that have both (recorded: the task's own actual, else its focus sessions) */
export function estimates(S) {
  return S.tasks.filter((t) => t.done && t.est).map((t) => ({ text: t.text, est: t.est, act: t.actual || sum(S.plan.focus.filter((f) => f.task === t.id), (f) => f.mins) })).filter((r) => r.act > 0);
}
export function goals(S) {
  const paid = S.truth ? F.repo(S.truth).paid : null, ctx = { tasks: S.tasks, goals: S.plan.goals, fin: S.money.goals, paid, accts: {} };
  const D = Object.fromEntries(P.DEPTS), out = P.goalTree(S.plan.goals).map(({ g, depth }) => { const p = P.goalProgress(g, ctx), ids = new Set(S.tasks.filter((t) => t.goal === g.id).map((t) => t.id)); return { id: g.id, title: g.title, depth, level: g.level, dept: D[g.dept] || '', dk: g.dept, deadline: g.deadline, pct: p.pct, how: p.text, pace: P.goalPace(g, p.pct, S.today), next: g.next, ms: g.milestones, from: 'Planner',
    acts: S.tasks.filter((t) => ids.has(t.id) && t.done && t.doneAt > S.now - 14 * 864e5).length, open: S.tasks.filter((t) => ids.has(t.id) && !t.done).length }; });
  for (const g of S.money.goals) out.push({ id: g.id, title: g.label, depth: 0, dept: 'Money', dk: 'money', pct: Math.min(100, Math.round(g.saved / g.target * 100)), how: `${F.money(g.saved)} of ${F.money(g.target)} saved`, ms: [], from: 'Money', deadline: '' });
  for (const g of S.argo) { const p = paid != null && g.type === 'paid' ? Math.min(100, Math.round(paid / g.target * 100)) : null; out.push({ id: g.id, title: g.name, depth: 0, dept: 'Trading', dk: 'trading', pct: p, how: p == null ? 'progress shows on the Argo page' : `${F.money(paid)} paid out so far`, ms: [], from: 'Argo', deadline: '' }); }
  return out;
}
/** habits he keeps in the planner and here, one list with a common 12-week record */
export function habits(S) {
  const log = {}; for (const m of S.own.marks) (log[m.day] = log[m.day] || {})[m.habit] = 1;
  const mk = (h, lg, from) => ({ ...h, from, st: P.habitStats(h, lg, S.today), did: (d) => !!(lg[d] && lg[d][h.id]) });
  return S.plan.habits.filter((h) => !h.archived).map((h) => mk(h, S.plan.habitLog, 'Planner')).concat(S.own.habits.map((h) => mk({ id: h.id, name: h.name, per: h.per || 'day', target: h.target || (h.per === 'week' ? 3 : 7), created: h.from }, log, 'here')));
}
/** decisions: how sure he was against how often he was right (Brier: 0 is perfect, 0.25 is a coin flip) */
export function decided(S) {
  const D = S.own.decisions.slice().sort((a, b) => b.day.localeCompare(a.day)), sc = D.filter((d) => (d.grade === 'right' || d.grade === 'wrong') && d.conf != null), bins = [[0, 59], [60, 79], [80, 100]].map(([a, b]) => { const x = sc.filter((d) => d.conf >= a && d.conf <= b), k = x.filter((d) => d.grade === 'right').length; return { a, b, n: x.length, k, said: mean(x.map((d) => d.conf)), was: x.length ? k / x.length * 100 : null }; });
  return { list: D, due: D.filter((d) => !d.grade && d.review && d.review <= S.today), open: D.filter((d) => !d.grade), scored: sc, bins, brier: sc.length ? mean(sc.map((d) => (d.conf / 100 - (d.grade === 'right' ? 1 : 0)) ** 2)) : null };
}

/* ------------------------------------------------------------------ money */
/** bills and subscriptions in the next n days: Money's repeating rows and Personal's bills (the same name and amount counts once) */
export function upcoming(S, n = 31) {
  const out = F.upcoming(S.money, S.now / 1000, n).map((u) => ({ ...u, from: 'Money' })), end = P.addDays(S.today, n);
  for (const b of S.bills) { let d = b.due, k = 0; while (d < S.today && b.every !== 'once' && k++ < 700) d = b.every === 'week' ? P.addDays(d, 7) : P.addMonths(d, b.every === 'year' ? 12 : 1, +b.due.slice(8)); if (d < S.today || d > end || out.some((o) => same(o.label, b.name) && Math.abs(o.usd - b.usd) < 0.01)) continue; out.push({ label: b.name, usd: b.usd, due: d, inDays: P.daysBetween(S.today, d), scope: 'personal', kind: 'bill', from: 'Personal' }); }
  return out.sort((a, b) => a.due.localeCompare(b.due));
}
export const recurNow = (S) => S.money.recur.filter((r) => r.start <= ym(S.today) && (!r.end || ym(S.today) <= r.end));
/** the same thing paid twice? names that share their first real word, or the same amount and kind */
export function duplicates(S) {
  const r = recurNow(S), out = [], w = (s) => (s.toLowerCase().match(/[a-z0-9]{4,}/) || [''])[0];
  for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (w(r[i].label) && w(r[i].label) === w(r[j].label)) out.push([r[i], r[j]]);
  return out;
}
/** this month's spending by name against the average of the 3 full months before it */
export function spendMoves(S) {
  const cur = ym(S.today), prev = F.monthsBack(cur, 4).slice(0, 3), by = {};
  for (const s of S.money.spend) { const k = s.label || (s.scope === 'business' ? 'Business, no name' : 'Personal, no name'), o = by[k.toLowerCase()] || (by[k.toLowerCase()] = { label: k, scope: s.scope, now: 0, before: 0, n: 0 }); if (ym(s.date) === cur) o.now += s.usd; else if (prev.includes(ym(s.date))) { o.before += s.usd / 3; o.n++; } }
  return Object.values(by).filter((o) => o.now && o.n >= 2 && o.now > o.before * 1.25 && o.now - o.before >= 10).sort((a, b) => (b.now - b.before) - (a.now - a.before));
}
export function streams(S) {
  const K = [['payout', 'MFFU payouts', 'recorded'], ['mercury', 'Marketing company', 'yours'], ['biz', 'Other business', 'yours'], ['job', 'Job', 'yours'], ['other', 'Other', 'yours']], full = S.months.filter((m) => !m.partial);
  const out = K.map(([k, label, kind]) => { const v = S.months.map((m) => m[k]), f = full.map((m) => m[k]), a = mean(f.slice(-3)) || 0, b = mean(f.slice(-6, -3)) || 0; return { k, label, kind, v, total: round(sum(v), 2), avg3: round(a, 2), grow: b > 0 ? a / b - 1 : null, on: f.filter((x) => x > 0).length }; }).filter((s) => s.total);
  const tot = sum(out, (s) => s.total); return out.map((s) => ({ ...s, share: tot ? s.total / tot : 0 })).sort((a, b) => b.total - a.total);
}
export function balances(S) {
  const last = new Map(); for (const a of S.own.accounts.slice().sort((x, y) => x.day.localeCompare(y.day))) last.set(a.name.toLowerCase() + a.scope, a); const L = [...last.values()];
  const by = (sc) => { const x = L.filter((a) => a.scope === sc), as = sum(x.filter((a) => a.kind !== 'owe'), (a) => a.amount), ow = sum(x.filter((a) => a.kind === 'owe'), (a) => a.amount); return { list: x, own: as, owe: ow, net: as - ow, asof: x.map((a) => a.day).sort()[0] || '' }; };
  return { personal: by('personal'), business: by('business'), trading: by('trading'), any: L.length > 0, n: L.length };
}
/** months to a target at a steady amount and yearly growth; null = it never gets there */
export function monthsTo(target, saved, monthly, growth) { let v = saved, m = 0; const g = (growth || 0) / 1200; if (v >= target) return 0; while (m < 600) { v = v * (1 + g) + monthly; m++; if (v >= target) return m; } return null; }

/* ------------------------------------------------------------------ looking ahead: every assumption is an argument */
export const SCEN = [['low', 'Careful', 0.5, 1.5], ['mid', 'Middle', 1, 1], ['high', 'Hopeful', 1.5, 0.6]];
/** 12 months of the agency: A = { clients, monthly, add (new clients a month), churn (% a month), setup ($ a new client), costs ($ a month), hours (a client a month), build (hours a new client), cap (hours a month) } */
export function forecast(A, months = 12) {
  return Object.fromEntries(SCEN.map(([id, label, up, down]) => {
    let c = A.clients, cash = 0; const rows = [];
    for (let m = 1; m <= months; m++) { const add = A.add * up; c = Math.max(0, c * (1 - Math.min(100, A.churn * down) / 100) + add); const rev = c * A.monthly + add * A.setup, net = rev - A.costs, hrs = c * A.hours + add * A.build; cash += net; rows.push({ m, clients: round(c, 1), rev: round(rev), net: round(net), cash: round(cash), hours: round(hrs, 1), full: A.cap > 0 && hrs > A.cap }); }
    return [id, { id, label, rows, up, down, fullAt: (rows.find((r) => r.full) || {}).m || null }];
  }));
}
/** the Future simulator: what a set of choices changes from today, month by month. B = today's base, L = the choices, U = the unknowns with a low / mid / high each.
 *  Trading income is never assumed: the base only holds what was really paid out. */
export function simulate(B, L, U, months = 12) {
  const run = (k, on) => {
    const u = (x) => U[x][k], X = on ? L : { clients: 0, ads: 0, cut: 0, auto: 0, hours: 0, lose: 0, dry: 0 }, ramp = Math.max(1, u('ramp')), rows = [];
    let cash = B.savings || 0, extra = 0;                                             // extra = clients on top of today's
    for (let m = 1; m <= months; m++) {
      const signed = (m <= ramp ? X.clients * u('close') / 100 / ramp : 0) + (X.ads && u('cac') ? X.ads / u('cac') : 0);
      extra = extra * (1 - u('churn') / 100) + signed;
      const inn = Math.max(0, B.income + extra * B.monthly + signed * B.setup + X.hours * 4.33 * u('perHour') * Math.min(1, m / ramp) - X.lose - (m <= X.dry ? B.payouts : 0));
      const out = Math.max(0, B.costs + X.ads - X.cut), hours = Math.max(0, B.hours + extra * B.perClient + signed * B.build + (X.hours - X.auto) * 4.33 - (X.lose ? B.perClient : 0));
      cash += inn - out; rows.push({ m, in: inn, out, net: inn - out, cash, hours, clients: Math.max(0, B.clients + extra - (X.lose ? 1 : 0)) });
    }
    return rows;
  };
  const base = run('mid', false), o = { base };
  for (const k of ['low', 'mid', 'high']) o[k] = run(k, true);
  o.delta = Object.fromEntries(['low', 'mid', 'high'].map((k) => [k, { net: o[k][months - 1].net - base[months - 1].net, cash: o[k][months - 1].cash - base[months - 1].cash, hours: (o[k][months - 1].hours - base[months - 1].hours) / 4.33, clients: o[k][months - 1].clients - base[months - 1].clients }]));
  return o;
}
/** the simulator's starting point, each line with where it comes from; a missing one is 0 and says so */
export function simBase(S) {
  const cs = clients(S).filter((c) => c.active && c.monthly), full = S.months.filter((m) => !m.partial).slice(-3), av = (k) => mean(full.map((m) => m[k])) || 0, mrr = mrrOf(cs), pk = S.offersData.packages[0], st = S.set;
  const ag = Math.max(mrr, av('mercury')), b = { clients: cs.length, monthly: cs.length ? round(mrr / cs.length) : pk ? pk.monthly : 79, setup: pk ? pk.price : 1500, income: round(ag + av('job') + av('biz') + av('other') + av('payout')), costs: round(av('allOut')), payouts: round(av('payout')), savings: S.money.plan.savings || 0, hours: 0, perClient: pk ? pk.monthly_hours : 1, build: pk ? pk.hours : 8 };
  b.hours = round(cs.length * b.perClient, 1); for (const k of Object.keys(b)) b[k] = st('sim.' + k, b[k]); b.known = b.income > 0 || b.costs > 0; b.biggest = cs.reduce((a, c) => (c.monthly > (a ? a.monthly : 0) ? c : a), null); return b;
}
