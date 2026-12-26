/* PLAN MY DAY / PLAN MY WEEK: the engine (p-auto 2026-12-26). Pure: no page, no clock, no storage; same entries in = same plan out.
 * make(C) takes the planner's own core (plancore.js), so there is never a second copy of it. One solver does a day and a week: a week is seven
 * day frames, a day is one. It only proposes. Events, fixed commitments and tasks with a set time are never moved.
 *
 *   ctx  = { st, tasks, today, nowMin, rules, extra: { day: [{ s, e, title, kind }] }, draft, what }
 *   draft = { est: { id: min }, skip: { id: 1 }, at: { id: { day, s } }, push: { id: day }, part: { id: min }, redo }   what he changed before accepting
 *   what  = null | { k: 'late' | 'over' | 'tired' | 'lose' | 'long' | 'skip' | 'off' | 'shift', ... }     the what-if on top of it
 *   plan = { days: [frame], blocks: [{ id, day, s, e, why: [..], late, src, energy }], out: [{ id, why, fix }], ... }  (minutes of the local day) */

export const RULES = { ready: 30, stop: 60, travel: 15, brk: 10, run: 100, full: 80, ahead: true, nq: false };
const LIMITS = { ready: [0, 180], stop: [0, 240], travel: [0, 90], brk: [5, 30], run: [45, 240], full: [40, 100] };
export function normRules(r) {
  const o = { ...RULES }, x = r && typeof r === 'object' ? r : {};
  for (const k of Object.keys(LIMITS)) { const n = Number(x[k]); if (x[k] != null && Number.isFinite(n)) o[k] = Math.min(LIMITS[k][1], Math.max(LIMITS[k][0], Math.round(n))); }
  if (typeof x.ahead === 'boolean') o.ahead = x.ahead; if (typeof x.nq === 'boolean') o.nq = x.nq;
  return o;
}

/* what kind of thing a task is, from its own words: only used where he set nothing himself, and always said out loud as a guess */
const WORDS = [
  [/\b(call|ring|phone)\b/i, { len: 20, kind: 'call' }],
  [/\b(text|message|dm|reply|email|e-mail|mail)\b/i, { len: 15, energy: 'low' }],
  [/\b(groceries|grocery|shopping|store|pick ?up|drop ?off|errands?|post office|haircut|barber)\b/i, { len: 45, energy: 'low', kind: 'errand' }],
  [/\b(dentist|doctor|insurance|bank|dmv|appointment|landlord)\b/i, { len: 20, kind: 'office' }],
  [/\b(clean|laundry|dishes|tidy|vacuum|trash|wash)\b/i, { len: 30, energy: 'low' }],
  [/\b(read|watch|listen)\b/i, { len: 30, energy: 'low' }],
  [/\b(build|write|design|code|draft|study|learn|proposal|homepage|edit|record|film)\b/i, { len: 60, energy: 'high' }],
  [/\b(plan|review|research|prepare|prep)\b/i, { len: 45 }],
  [/\b(gym|workout|run|lift|train)\b/i, { len: 60, kind: 'gym' }],
];
export function hint(text) { const o = {}; for (const [re, x] of WORDS) if (re.test(text)) { for (const k of Object.keys(x)) if (o[k] == null) o[k] = x[k]; } return o; }
const REMOTE = /zoom|meet\b|teams|https?:|phone|call|online|facetime|remote|home|virtual|discord/i;
const key = (s) => String(s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const r5 = (m) => Math.ceil(m / 5) * 5;

export function make(C) {
  const dur = C.fmtDur, tm = (m) => C.fmtTime(C.toHm(Math.min(1439, m)));
  const span = (n) => { const m = Math.max(0, Math.round(n)); if (m < 60) return `${m}\u00a0min`; const h = Math.floor(m / 60), r = m % 60; return r ? `${h}\u00a0h\u00a0${r}\u00a0min` : `${h}\u00a0h`; };
  const clash = (a, b, c, d) => a < d && c < b;

  /* ---------------------------------------------------------------- the US stock market's full holidays (the cash session does not open) */
  function closedNY(day) {
    const [y, m, d] = day.split('-').map(Number), w = C.dow(day), md = day.slice(5), nth = Math.ceil(d / 7), last = d + 7 > C.daysInMonth(y, m);
    if (w === 0 || w === 6) return true;
    const obs = (x) => md === x || (w === 5 && C.addDays(day, 1).slice(5) === x && x !== '01-01') || (w === 1 && C.addDays(day, -1).slice(5) === x);
    if (['01-01', '06-19', '07-04', '12-25'].some(obs)) return true;
    if (w === 1 && ((m === 1 && nth === 3) || (m === 2 && nth === 3) || (m === 5 && last) || (m === 9 && nth === 1))) return true;
    if (w === 4 && m === 11 && nth === 4) return true;
    if (w === 5) { const a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30, l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7, q = Math.floor((a + 11 * h + 22 * l) / 451), mo = Math.floor((h + l - 7 * q + 114) / 31), da = ((h + l - 7 * q + 114) % 31) + 1; if (C.addDays(day, 2) === `${y}-${String(mo).padStart(2, '0')}-${String(da).padStart(2, '0')}`) return true; }
    return false;
  }
  /** the NQ cash session on this phone's clock, as information: null on weekends and market holidays */
  function session(day) {
    for (const ny of [day, C.addDays(day, -1), C.addDays(day, 1)]) {
      if (closedNY(ny)) continue;
      const a = C.etToLocal(ny, '09:30'), b = C.etToLocal(ny, '16:00'); if (a.day !== day) continue;
      return { s: C.toMin(a.time), e: b.day === day ? C.toMin(b.time) : 1440, same: a.time === '09:30' };
    }
    return null;
  }

  /* ---------------------------------------------------------------- how long things take him */
  /** his real pace: minutes used / minutes estimated over finished tasks that have both (5 or more, else null) */
  function pace(tasks) {
    const x = tasks.filter((t) => t.done && t.est && t.actual >= 3).sort((a, b) => b.doneAt - a.doneAt).slice(0, 30); if (x.length < 5) return null;
    const r = x.map((t) => t.actual / t.est).sort((a, b) => a - b), mid = r.length % 2 ? r[(r.length - 1) / 2] : (r[r.length / 2 - 1] + r[r.length / 2]) / 2;
    return { x: Math.min(2, Math.max(0.6, mid)), n: x.length };
  }
  /** { min, src: 'set' | 'yours' | 'pace' | 'last' | 'word' | 'usual', say } */
  function lengthOf(t, ctx) {
    const pt = ctx.draft && ctx.draft.part && ctx.draft.part[t.id]; if (pt) { const all = lengthOf(t, { ...ctx, draft: { ...ctx.draft, part: null } }).min; return { min: Math.min(pt, all), src: 'part', say: `${span(Math.min(pt, all))} of ${span(all)}` }; }
    const d = ctx.draft && ctx.draft.est && ctx.draft.est[t.id]; if (d) return { min: d, src: 'set', say: `${span(d)}, you set it` };
    const left = (m) => (t.actual && t.actual < m ? Math.max(10, r5(m - t.actual)) : m), part = t.actual && t.est && t.actual < t.est;
    if (t.est) {
      const p = ctx.pace; if (part) return { min: left(t.est), src: 'yours', say: `${span(left(t.est))} left of ${span(t.est)}` };
      if (p && Math.abs(p.x - 1) >= 0.1) { const m = Math.max(5, r5(t.est * p.x)); if (m !== t.est) return { min: m, src: 'pace', say: `${span(m)}: you said ${t.est}, your last ${p.n} ran ${p.x.toFixed(1)}x` }; }
      return { min: t.est, src: 'yours', say: span(t.est) };
    }
    const k = key(t.text), last = ctx.past.get(k); if (last) return { min: Math.max(5, r5(last)), src: 'last', say: `${span(r5(last))}, like last time` };
    const w = hint(t.text); if (w.len) return { min: w.len, src: 'word', say: `about ${span(w.len)}, a guess` };
    const def = ctx.st.prefs.defEst || 30; return { min: def, src: 'usual', say: `about ${span(def)}, a guess` };
  }

  /* ---------------------------------------------------------------- one day as a frame: when it starts, when it stops, what is already in it */
  function frame(ctx, day) {
    const { st, rules: R } = ctx, W = C.dayWindow(st.prefs), w = ctx.what, isT = day === ctx.today, on = w && (w.day ? w.day === day : true), buf = st.prefs.buffer != null ? st.prefs.buffer : 5;
    let from = W.wake + R.ready, to = Math.max(W.wake + 60, W.sleep - R.stop);
    if (isT) from = Math.max(from, r5(ctx.nowMin + 2));
    if (on && w.k === 'late') from += w.min || 60;
    let busy = [];
    const add = (s, e, title, kind, x) => { if (e > s) busy.push({ s, e, title, kind, pre: buf, post: buf, ...(x || {}) }); };
    for (const f of C.fixedOn(st.prefs.fixed, day)) add(f.s, f.e, f.label, f.kind === 'sleep' ? 'sleep' : 'fixed', { cal: f.kind === 'work' ? 'work' : f.kind === 'gym' ? 'fitness' : 'fixed', work: f.kind === 'work' });
    const allDay = [];
    for (const e of C.expand(st.events, day, day)) {
      if (!e.start) { allDay.push(e.title); continue; }
      if (on && w.k === 'skip' && w.id === e.id) continue;
      const s = C.toMin(e.start), go = e.loc && !REMOTE.test(e.loc) ? R.travel : 0;
      add(s, e.end ? C.toMin(e.end) : Math.min(1440, s + 60), e.title, 'event', { id: e.id, cal: e.cal, work: e.cal === 'work', loc: e.loc, pre: Math.max(buf, go), post: Math.max(buf, go), go });
    }
    for (const x of (ctx.extra && ctx.extra[day]) || []) add(x.s, x.e, x.title, x.kind || 'google', { cal: 'google' });
    if (on && w.k === 'over') { const x = busy.filter((b) => b.work).sort((a, b) => b.e - a.e)[0]; if (x) { x.e = Math.min(1440, x.e + (w.min || 60)); x.over = true; } }
    if (on && w.k === 'lose') add(w.s, w.e, w.title || 'Something came up', 'what');
    if (on && w.k === 'shift') add(w.s, w.e, 'Extra shift', 'what');
    if (on && w.k === 'off') add(0, 1440, 'Day off', 'what');
    const mkt = session(day);
    if (R.nq && mkt) add(mkt.s, Math.min(1440, mkt.s + 30), 'NQ open, kept clear', 'nq');
    const hard = busy.slice();
    for (const t of ctx.tasks) if (!t.done && t.time && t.due === day && t.status !== 'someday') { const n = ctx.len(t).min, s = C.toMin(t.time); add(s, Math.min(1440, s + n), t.text, 'timed', { id: t.id }); }
    /* blocks he already accepted stay, unless they slipped, an event now sits on them, or he asked to start over */
    if (!(ctx.draft && ctx.draft.redo)) for (const t of ctx.tasks) if (ctx.keeps(t) && t.block.day === day && !ctx.moves.has(t.id)) add(C.toMin(t.block.start), C.toMin(t.block.end), t.text, 'kept', { id: t.id });
    busy.sort((a, b) => a.s - b.s || a.e - b.e);
    const room = Math.max(0, to - from), free = C.freeSlots(busy, from, Math.max(from, to)).reduce((a, [x, y]) => a + y - x, 0);
    return { day, from, to, busy, hard, allDay, mkt, room, free, buf, blocks: [], used: 0, peak: peak(st.prefs.peak, W) };
  }
  const peak = (p, W) => (p === 'afternoon' ? [720, 1020] : p === 'evening' ? [1020, W.sleep] : [W.wake, 720]);
  const peakWord = (p) => (p === 'afternoon' ? 'afternoon' : p === 'evening' ? 'evening' : 'morning');

  /** everything the solver needs, once */
  function ready(ctx) {
    const c = { ...ctx, rules: normRules(ctx.rules), draft: ctx.draft || {}, what: ctx.what || null };
    c.byId = C.byIdMap(c.tasks); c.pace = pace(c.tasks); c.past = new Map();
    for (const t of c.tasks.filter((x) => x.done && x.actual >= 3).sort((a, b) => a.doneAt - b.doneAt)) c.past.set(key(t.text), t.actual);
    const L = new Map(); c.len = (t) => { if (!L.has(t.id)) { const x = lengthOf(t, c); if (c.what && c.what.k === 'long') x.min = r5(x.min * (c.what.x || 1.25)); L.set(t.id, x); } return L.get(t.id); };
    c.keeps = (t) => !t.done && !!t.block && t.status !== 'someday' && t.status !== 'waiting' && !(t.time && t.due === t.block.day) && !(c.draft.skip && c.draft.skip[t.id]) && !(c.draft.at && c.draft.at[t.id]) && !(c.draft.push && c.draft.push[t.id]) && !(c.draft.est && c.draft.est[t.id]) && !(c.draft.part && c.draft.part[t.id]);
    c.slipped = new Set(C.missedBlocks(c.tasks, c.today, c.nowMin).filter((t) => t.status !== 'someday' && t.status !== 'waiting').map((t) => t.id));
    c.moves = new Map([...c.slipped].map((id) => [id, 'slipped']));
    for (const t of c.tasks) if (c.keeps(t) && !c.moves.has(t.id)) {   // an event was put on top of it afterwards
      const f = frame({ ...c, tasks: [], keeps: () => false, moves: new Map() }, t.block.day), s = C.toMin(t.block.start), e = C.toMin(t.block.end), hit = f.busy.find((b) => b.kind !== 'sleep' && clash(s, e, b.s, b.e));
      const run = t.block.day === c.today && s <= c.nowMin;
      if (hit && !run) c.moves.set(t.id, hit.title);
    }
    return c;
  }

  /* ---------------------------------------------------------------- which tasks, and how much each one matters */
  function jobs(c, days, week) {
    const first = days[0], end = days[days.length - 1], out = [], D = c.draft;
    /* a later day never takes what is still today's to do; once today is over, tomorrow does */
    const W = C.dayWindow(c.st.prefs), over0 = first === C.addDays(c.today, 1) && W.sleep - c.rules.stop - c.nowMin < 30, ahead = first > c.today && !over0;
    /* the page's own Top 3 (what he set or pinned), else the focus Today suggests: that one leads the day here too */
    const T3 = C.dayTop3(c.st, c.tasks, first).filter((x) => x.task && !x.done).map((x) => x.task), sg = T3.length ? null : C.suggestFocus(c.st, c.tasks.filter((t) => !t.time), first, C.dayFocusOf(c.st, first)), lead = T3[0] || (sg && sg.task) || '';
    for (const t of c.tasks) {
      if (t.done || t.status === 'someday' || t.status === 'waiting' || (D.skip && D.skip[t.id]) || (D.push && D.push[t.id])) continue;
      if (t.time && t.due) continue;                                   // a set time is his decision
      const mv = c.moves.get(t.id), fixedAt = D.at && D.at[t.id];
      if (ahead && !fixedAt && t.top !== first && !T3.includes(t.id) && ((t.due && t.due < first) || (mv && !t.due && !days.includes(t.block.day)))) continue;
      if (t.block && !mv && !D.redo && !fixedAt && !(D.est && D.est[t.id]) && !(D.part && D.part[t.id])) continue;     // already has its place
      if (t.block && !mv && !days.includes(t.block.day)) continue;
      const pinned = days.includes(t.top) || T3.includes(t.id), isDue = !!t.due && t.due <= end, today = (days.includes(c.today) || over0) && t.status === 'today' && !t.due;
      let must = pinned || isDue || today || !!mv || !!(fixedAt && days.includes(fixedAt.day)) || !!(t.block && days.includes(t.block.day)), opt = false;
      if (fixedAt && !days.includes(fixedAt.day)) continue;
      if (!must) {
        if (t.status === 'inbox') continue;
        if (t.due) opt = c.rules.ahead && C.daysBetween(end, t.due) <= 3; else opt = c.rules.ahead && (week || t.prio === 1);
        if (!opt) continue;
      }
      const L = c.len(t), w = hint(t.text), en = t.energy || (t.prio === 1 && L.min >= 45 ? 'high' : w.energy || 'med'), over = !!t.due && t.due < first;
      const v = (must ? 100 : 12) + (pinned ? 120 : 0) + (over ? 60 : 0) + (mv ? 40 : 0) + ([0, 200, 70, 25][t.prio] || 0) + (must && t.due === first ? 15 : 0) + (t.goal ? 8 : 0) + (t.id === lead ? 30 : 0);
      const due = over ? first : t.due && t.due <= end ? t.due : today ? first : pinned ? (days.includes(t.top) ? t.top : first) : t.due || '';
      out.push({ t, id: t.id, len: L.min, L, en, guessed: !t.energy, kind: w.kind || '', v, must, due, over, mv, pin: fixedAt || null, lead: t.id === lead, top: T3.includes(t.id), deps: C.blockers(t, c.byId).map((x) => x.id) });
    }
    return out;
  }

  /* ---------------------------------------------------------------- placing one task: every start that is allowed, the cheapest one wins */
  const gapsOf = (F) => {   // free stretches with each neighbour's own buffer taken off
    const out = []; let cur = F.from; const all = F.busy.concat(F.blocks.map((b) => ({ s: b.s, e: b.e, pre: F.buf, post: F.buf }))).sort((a, b) => a.s - b.s || a.e - b.e);
    for (const b of all) { if (b.e + b.post <= cur) continue; if (b.s - b.pre > cur) out.push([cur, Math.min(b.s - b.pre, F.to)]); cur = Math.max(cur, b.e + b.post); if (cur >= F.to) break; }
    if (cur < F.to) out.push([cur, F.to]);
    return out.filter(([a, b]) => b - a >= 5);
  };
  function runOk(F, R, s, e) {   // no more than R.run minutes of tasks in a row without a break
    let a = s, b = e, sum = e - s, n = 1;
    const near = F.blocks.concat(F.busy.filter((x) => x.kind === 'kept' || x.kind === 'timed'));
    for (let hit = true; hit;) { hit = false; for (const x of near) { if (x.e <= a && a - x.e < R.brk) { sum += x.e - x.s; a = x.s; n++; hit = true; } else if (x.s >= b && x.s - b < R.brk) { sum += x.e - x.s; b = x.e; n++; hit = true; } } }
    return n === 1 || sum <= R.run;
  }
  function cost(c, F, j, s, gap, k, week) {
    if (c.tight && j.must && !(c.tight === 2 && (j.lead || j.top))) return (gap[1] - gap[0] - j.len) / 10 + (s === gap[0] || s === r5(gap[0]) ? 0 : 30) + k * 5;
    const e = s + j.len, [p0, p1] = F.peak; let x = (s - F.from) / 60 * (j.lead ? 12 : j.top ? 6 : j.t.prio === 1 ? 5 : j.t.prio === 2 ? 2.4 : 1);
    const inPeak = Math.max(0, Math.min(e, p1) - Math.max(s, p0)) / j.len;
    if (j.en === 'high') x += (1 - inPeak) * 26 + (s > 1140 ? 10 : 0); else if (j.en === 'low') x += inPeak * (j.lead || j.top ? 3 : 14);
    if (j.kind === 'call') x += s < 540 || e > 1230 ? 45 : 0;
    if (j.kind === 'office') x += (s < 540 || e > 1020 ? 40 : 0) + ([0, 6].includes(C.dow(F.day)) ? 25 : 0);
    if (j.kind === 'errand') x += s < 510 || e > 1260 ? 35 : 0;
    x += s % 30 === 0 ? 0 : s % 15 === 0 ? 0.6 : 2.2;
    const before = s - gap[0], after = gap[1] - e; if (before > 0 && before < 15) x += 3; if (after > 0 && after < 15) x += 2;
    const mate = F.blocks.find((b) => Math.abs(b.e - s) <= 15 || Math.abs(e - b.s) <= 15);
    if (mate) { const m = c.byId.get(mate.id); if ((j.t.project && m.project === j.t.project) || (j.len <= 20 && mate.e - mate.s <= 20)) x -= 4; }
    const was = c.stay && c.stay.get(j.id); if (was && (was.day !== F.day || was.s !== s)) x += Math.min(12, 5 + (was.day === F.day ? Math.abs(was.s - s) / 40 : 6));   // a changed version moves as little as it can
    if (week) {
      const load = (F.used + j.len) / Math.max(60, F.free); x += load * load * 30 + k * (j.t.prio === 1 ? 3.2 : j.t.prio === 2 ? 2 : j.due ? 0.8 : 0.5);
      if (j.due) { const late = C.daysBetween(j.due, F.day); if (late > 0) x += 80 + late * 60; else if (late === 0 && !j.over && (j.len >= 60 || j.t.prio === 1)) x += 9; else if (late < 0) x += Math.min(4, -late) * 0.6; }
    }
    return x;
  }
  /* getting ahead is only worth it in a decent hour: never a long one late in the evening */
  const niceFor = (F, j, s) => s + j.len <= 1170 && (j.en !== 'high' || (s < F.peak[1] && s + j.len > F.peak[0]) || s + j.len <= 1080);
  function best(c, Fs, j, placed, week) {
    let hit = null; const at = placed;
    let minDay = '', minM = 0; for (const d of j.deps) { const p = at.get(d); if (p && (p.day > minDay || (p.day === minDay && p.e > minM))) { minDay = p.day; minM = p.e; } }
    Fs.forEach((F, k) => {
      if (F.day < minDay || (j.pin && j.pin.day !== F.day)) return;
      if (c.what && c.what.k === 'tired' && F.day === (c.what.day || Fs[0].day) && j.en === 'high' && !j.pin) return;
      if (!j.must && (F.used + j.len) > F.free * c.rules.full / 100) return;
      if (j.pin) { const s = j.pin.s; if (!F.busy.some((b) => clash(s, s + j.len, b.s, b.e)) && !F.blocks.some((b) => clash(s, s + j.len, b.s, b.e))) hit = { F, s, x: -99 }; return; }
      for (const g of gapsOf(F)) {
        const lo = Math.max(g[0], F.day === minDay ? minM + F.buf : 0); if (g[1] - lo < j.len) continue;
        const step = week ? 15 : 5, st = new Set([r5(lo), Math.floor((g[1] - j.len) / 5) * 5]); for (let s = Math.ceil(lo / step) * step; s + j.len <= g[1]; s += step) st.add(s);
        for (const s of st) { if (s < lo || s + j.len > g[1] || (!j.must && !week && !niceFor(F, j, s))) continue; const x = cost(c, F, j, s, g, k, week); if ((!hit || x < hit.x - 1e-9 || (Math.abs(x - hit.x) < 1e-9 && s < hit.s && F === hit.F)) && runOk(F, c.rules, s, s + j.len)) hit = { F, s, x }; }
      }
    });
    return hit;
  }
  const put = (hit, j, placed) => { const b = { id: j.id, day: hit.F.day, s: hit.s, e: hit.s + j.len, x: hit.x, j }; hit.F.blocks.push(b); hit.F.used += j.len; placed.set(j.id, b); return b; };
  const take = (Fs, b, placed) => { const F = Fs.find((f) => f.day === b.day); F.blocks = F.blocks.filter((x) => x !== b); F.used -= b.e - b.s; placed.delete(b.id); };

  function depOrder(list) {   // a task always comes after the ones it waits on
    const ids = new Map(list.map((j) => [j.id, j])), seen = new Set(), out = [];
    const go = (j, up) => { if (seen.has(j.id) || up.has(j.id)) return; up.add(j.id); for (const d of j.deps) if (ids.has(d)) go(ids.get(d), up); if (!seen.has(j.id)) { seen.add(j.id); out.push(j); } };
    for (const j of list) go(j, new Set()); return out;
  }
  function solve(c, days, week) {
    const J = jobs(c, days, week), ids = new Set(J.map((j) => j.id)), kept = new Map(), dead = [];
    const base = days.map((d) => frame(c, d)); for (const F of base) for (const b of F.busy) if (b.kind === 'kept' || b.kind === 'timed') kept.set(b.id, { id: b.id, day: F.day, s: b.s, e: b.e });
    let live = J, n = -1; while (n !== live.length) { n = live.length; live = live.filter((j) => { const d = j.deps.find((x) => !ids.has(x) && !kept.has(x)); if (d) { dead.push({ j, dep: d }); ids.delete(j.id); } return !d; }); }
    /* a very full list: only the ones that matter most compete for the room (the rest could never win it) */
    const top = live.filter((j) => j.must).sort((a, b) => (b.pin ? 1 : 0) - (a.pin ? 1 : 0) || b.v - a.v || a.t.created - b.t.created), rest = new Set(top.slice(week ? 120 : 60)); if (rest.size) live = live.filter((j) => !rest.has(j) && !j.deps.some((d) => [...rest].some((x) => x.id === d)));
    const tie = (a, b) => a.t.created - b.t.created || (a.id < b.id ? -1 : 1), dd = (j) => j.due || '9999';
    const pin = (f) => (a, b) => (b.pin ? 1 : 0) - (a.pin ? 1 : 0) || f(a, b) || tie(a, b), orders = [(a, b) => b.v - a.v, (a, b) => dd(a).localeCompare(dd(b)) || b.v - a.v, (a, b) => b.len - a.len || b.v - a.v, (a, b) => a.len - b.len || b.v - a.v, (a, b) => (b.en === 'high') - (a.en === 'high') || b.v - a.v];
    /* the last two only pack (tightest gap first): they win only when a full day would otherwise drop something */
    let win = null, tries = orders.map((f) => [f, false]);
    for (let i = 0; i < tries.length; i++) {
      const [f, tight] = tries[i]; c.tight = tight;
      const Fs = base.map((F) => ({ ...F, blocks: [] })), at = new Map(kept), out = [], must = depOrder(live.filter((j) => j.must).sort(pin(f))), opt = depOrder(live.filter((j) => !j.must).sort(pin((a, b) => b.v - a.v || dd(a).localeCompare(dd(b)))));
      const tryPut = (j) => { if (j.deps.some((d) => !at.has(d))) return false; const x = best(c, Fs, j, at, week); if (x) put(x, j, at); return !!x; };
      for (const j of must) if (!tryPut(j)) out.push(j);
      /* room for one that matters more: take one that matters less out, see if both (or the better one) fit */
      for (const j of out.slice().sort((a, b) => b.v - a.v)) {
        const cand = [...at.values()].filter((b) => b.j && !b.j.pin && b.j.v < j.v && !live.some((o) => o.deps.includes(b.id))).sort((a, b) => a.j.v - b.j.v);
        for (const b of cand) { take(Fs, b, at); if (tryPut(j)) { out.splice(out.indexOf(j), 1); if (!tryPut(b.j)) out.push(b.j); break; } const F = Fs.find((q) => q.day === b.day); F.blocks.push(b); F.used += b.e - b.s; at.set(b.id, b); }
      }
      const settle = () => { c.tight = false; let gain = 0; for (const b of [...at.values()].filter((q) => q.j && !q.j.pin).sort((p, q) => q.x - p.x)) { if (live.some((o) => o.deps.includes(b.id) && at.has(o.id))) continue; take(Fs, b, at); const x = best(c, Fs, b.j, at, week); if (x) { gain += b.x - x.x; put(x, b.j, at); } else { const F = Fs.find((q) => q.day === b.day); F.blocks.push(b); F.used += b.e - b.s; at.set(b.id, b); } } return gain; };
      if (!tight || !out.length) { settle(); if (settle() > 1) settle(); }
      for (const j of out.slice()) if (tryPut(j)) out.splice(out.indexOf(j), 1);
      for (const j of opt) tryPut(j);
      if (tight) { c.tight = false; for (const b of [...at.values()]) if (b.j && !b.j.pin) { take(Fs, b, at); const F = Fs.find((q) => q.day === b.day), g = gapsOf(F).find(([a, z]) => a <= b.s && z >= b.e) || [b.s, b.e]; b.x = cost(c, F, b.j, b.s, g, days.indexOf(b.day), week); F.blocks.push(b); F.used += b.e - b.s; at.set(b.id, b); } }   // packed ones are judged like the others
      const P = [...at.values()].filter((b) => b.j), val = P.reduce((a, b) => a + b.j.v - (b.j.due && b.day > b.j.due ? 35 * C.daysBetween(b.j.due, b.day) : 0), 0), x = P.reduce((a, b) => a + b.x, 0), sc = val * 10 - x;
      if (!win || sc > win.sc + 1e-6) win = { sc, Fs, at, out };
      if (i === orders.length - 1 && win.out.length) tries = tries.concat([[orders[2], true], [orders[0], true], ...[2, 0, 3].map((n) => [(a, b) => (b.lead - a.lead) || (b.top - a.top) || orders[n](a, b), 2])]);
    }
    c.tight = false;
    /* a full day packs by size: now the ones that matter trade places with the ones that matter less, wherever both still fit */
    const back = (b) => { const F = win.Fs.find((q) => q.day === b.day); F.blocks.push(b); F.used += b.e - b.s; win.at.set(b.id, b); }, linked = new Set(live.flatMap((j) => (j.deps.length ? [j.id, ...j.deps] : [])));
    for (let round = 0, go = true; go && round < 3; round++) {
      go = false; const L = [...win.at.values()].filter((b) => b.j && !b.j.pin && b.j.must && !linked.has(b.id)).sort((a, b) => b.j.v - a.j.v).slice(0, 14).map((b) => b.id);
      for (let i = 0; i < L.length; i++) for (let k = i + 1; k < L.length; k++) {
        const a = win.at.get(L[i]), b = win.at.get(L[k]), was = a.x + b.x; take(win.Fs, a, win.at); take(win.Fs, b, win.at);
        let done = false;
        for (const [p, q] of [[a, b], [b, a]]) {
          const x = best(c, win.Fs, p.j, win.at, week), na = x && put(x, p.j, win.at), y = na && best(c, win.Fs, q.j, win.at, week), nb = y && put(y, q.j, win.at);
          if (nb && na.x + nb.x < was - 0.5) { done = go = true; break; }
          if (nb) take(win.Fs, nb, win.at); if (na) take(win.Fs, na, win.at);
        }
        if (!done) { back(a); back(b); }
      }
    }
    if (rest.size) win.out = win.out.concat([...rest]);
    return { ...win, dead, J };
  }

  /* ---------------------------------------------------------------- the words: why it is there */
  function whyOf(c, F, b, week) {
    const { j } = b, t = j.t, W = []; const [p0, p1] = F.peak, pw = peakWord(c.st.prefs.peak);
    if (j.pin) W.push('You put it at this time');
    if (j.mv === 'slipped') W.push(`Slipped from ${C.dayWordLc(t.block.day, c.today) === 'today' ? '' : C.dayWord(t.block.day, c.today) + ' '}${C.fmtTime(t.block.start)}`);
    else if (j.mv) W.push(`${j.mv} is now on its old time`);
    if (j.top || t.top === b.day) W.push('In your top 3');
    if (j.over) W.push(t.due === c.today ? 'Was due today' : `Overdue since ${C.dayWordLc(t.due, c.today)}`);
    else if (t.due) { const k = C.daysBetween(b.day, t.due); W.push(k < 0 ? `${-k === 1 ? 'A day' : -k + ' days'} after its date: no room sooner` : k === 0 ? (b.day === c.today ? 'Due today' : 'On its due day') : `Due ${C.dayWordLc(t.due, c.today)}, so ${k === 1 ? 'a day' : k + ' days'} early`); }
    else if (t.status === 'today' && j.must) W.push(b.day === c.today ? 'You put it on today' : 'Left over from today');
    if (!j.must) W.push('Fits your free time');
    const dep = j.deps.map((d) => c.byId.get(d)).find(Boolean); if (dep) W.push(`After "${dep.text}"`);
    if (j.en === 'high' && !j.pin) W.push(b.s < p1 && b.e > p0 ? `Your ${pw} is your best time` : `No gap that long in your ${pw}`);
    else if (j.en === 'low' && !j.pin && (b.s >= p1 || b.e <= p0)) W.push(`Light, so not in your ${pw}`);
    else if (j.kind === 'office' && b.s >= 540 && b.e <= 1020) W.push('Offices are open'); else if (j.kind === 'call' && b.s >= 540) W.push('A fair hour to call');
    const nx = F.busy.filter((x) => x.s >= b.e && x.s - b.e <= x.pre + 15 && x.kind !== 'sleep')[0]; if (nx && W.length < 3) W.push(nx.go ? `Leaves ${nx.go} min to get to ${nx.title}` : `Done before ${nx.title}`);
    return W.slice(0, 3);
  }
  /** a slot for one task on one day, beside everything already there (and beside `also`) */
  function slotOn(c, day, j, also, len) {
    const F = frame(c, day), jj = { ...j, len: len || j.len, deps: [], pin: null, must: true }; for (const b of also || []) if (b.day === day) F.blocks.push(b);
    const x = best({ ...c, what: null }, [F], jj, new Map(), false); return x ? { day, s: x.s, e: x.s + jj.len } : null;
  }

  function finish(c, days, week) {
    const R = solve(c, days, week), blocks = [], also = [];
    for (const F of R.Fs) { F.blocks.sort((a, b) => a.s - b.s); for (const b of F.blocks) blocks.push({ id: b.id, day: b.day, s: b.s, e: b.e, why: whyOf(c, F, b, week), len: b.j.L, energy: b.j.en, late: !!b.j.due && !b.j.over && b.day > b.j.due, opt: !b.j.must, moved: b.j.mv || '', pin: !!b.j.pin }); }
    also.push(...blocks);
    /* what he chose to send to another day */
    const pushed = [];
    for (const id of Object.keys(c.draft.push || {})) { const t = c.byId.get(id), day = c.draft.push[id]; if (!t || t.done) continue; const L = c.len(t), w = hint(t.text), s = slotOn(c, day, { t, id, len: L.min, en: t.energy || w.energy || 'med', kind: w.kind || '', v: 100, due: '' }, also); const row = { id, day, s: s ? s.s : null, e: s ? s.e : null, len: L }; pushed.push(row); if (s) also.push(row); }
    const out = [], held = also.slice();   // two ways out never point at the same hour
    for (const x of R.dead) if (x.j.must) out.push({ id: x.j.id, why: `Waits on "${(c.byId.get(x.dep) || { text: 'another task' }).text}"`, wait: true, day: null, short: 0 });
    for (const j of R.out.sort((a, b) => b.v - a.v)) {
      let day = null, short = 0;
      if (!week && held.length < also.length + 8) {
        for (let k = 1; k <= 6 && !day; k++) day = slotOn(c, C.addDays(days[0], k), j, held);
        if (day) held.push(day);
        const big = Math.max(0, ...R.Fs.flatMap((F) => gapsOf(F).map(([a, b]) => b - a))), s = Math.floor(Math.min(big, j.len - 5) / 5) * 5; if (j.len >= 60 && s >= 20 && s >= j.len * 0.3) short = s;
      }
      const tired = c.what && c.what.k === 'tired' && j.en === 'high';
      out.push({ id: j.id, why: j.deps.length && j.deps.some((d) => R.out.some((o) => o.id === d)) ? 'The one before it does not fit' : tired ? 'Needs a fresh head' : `Needs ${span(j.len)} in one piece`, len: j.L, day, short });
    }
    const frames = R.Fs.map((F) => ({ day: F.day, from: F.from, to: F.to, busy: F.busy, allDay: F.allDay, mkt: F.mkt, free: F.free, used: F.used, left: Math.max(0, F.free - F.used), peak: F.peak, buf: F.buf, n: F.blocks.length }));
    const work = blocks.reduce((a, b) => a + b.e - b.s, 0), lastD = frames[frames.length - 1], inbox = c.tasks.filter((t) => !t.done && t.status === 'inbox' && !t.due).length;
    const kept = frames.flatMap((F) => F.busy.filter((b) => b.kind === 'kept').map((b) => ({ ...b, day: F.day })));
    const ends = blocks.filter((b) => b.day === lastD.day).map((b) => b.e).concat(kept.filter((b) => b.day === lastD.day).map((b) => b.e), lastD.busy.filter((b) => b.kind === 'timed').map((b) => b.e));
    return { days, week: !!week, frames, blocks, out, pushed, kept, work, free: frames.reduce((a, F) => a + F.free, 0), left: frames.reduce((a, F) => a + F.left, 0), end: ends.length ? Math.max(...ends) : null, inbox, guesses: blocks.filter((b) => ['word', 'usual'].includes(b.len.src)).length, pace: c.pace, must: R.J.filter((j) => j.must).length };
  }
  const planDay = (ctx, day) => finish(ready(ctx), [day], false);
  function planWeek(ctx, start, n) { const d = []; for (let k = 0; k < (n || 7); k++) d.push(C.addDays(start, k)); return finish(ready(ctx), d, true); }

  /* ---------------------------------------------------------------- if things run long: walk the day with every task x longer */
  function strain(p, x) {
    const F = p.frames[0], list = p.blocks.concat(p.kept).filter((b) => b.day === F.day).sort((a, b) => a.s - b.s), hard = F.busy.filter((b) => b.kind !== 'kept' && b.kind !== 'sleep'); let cur = 0, end = 0; const spill = [];
    for (const b of list) {
      const len = Math.round((b.e - b.s) * (x || 1.25)); let s = Math.max(b.s, cur);
      for (let hit = true; hit;) { hit = false; for (const q of hard) if (clash(s, s + len, q.s, q.e)) { s = q.e; hit = true; } }
      if (s + len > F.to) { spill.push(b.id); continue; } cur = s + len + F.buf; end = Math.max(end, s + len);
    }
    return { ok: !spill.length, end, spill };
  }

  /* ---------------------------------------------------------------- what changed between two versions of the plan */
  function compare(a, b) {
    const A = new Map(a.blocks.map((x) => [x.id, x])), B = new Map(b.blocks.map((x) => [x.id, x]));
    return { gone: a.blocks.filter((x) => !B.has(x.id)).map((x) => x.id), fresh: b.blocks.filter((x) => !A.has(x.id)).map((x) => x.id),
      moved: b.blocks.filter((x) => A.has(x.id) && (A.get(x.id).s !== x.s || A.get(x.id).day !== x.day)).map((x) => ({ id: x.id, from: { day: A.get(x.id).day, s: A.get(x.id).s }, to: { day: x.day, s: x.s } })), end: [a.end, b.end], left: [a.left, b.left] };
  }

  /* ---------------------------------------------------------------- the what-ifs worth asking about this day / this week */
  function whatIfs(ctx, p) {
    const out = [], F = p.frames[0], work = F.busy.filter((b) => b.work).sort((a, b) => b.e - a.e)[0], T = ctx.today;
    if (!p.week) {
      if (work && work.e > F.from) out.push({ k: 'over', min: 60, label: 'Work runs 1 h over' });
      if (F.to - F.from > 180) out.push({ k: 'late', min: 60, label: F.day === T ? 'I lose the next hour' : 'I start 1 h later' });
      out.push({ k: 'long', x: 1.25, label: 'Everything takes longer' });
      if (p.blocks.some((b) => b.energy === 'high')) out.push({ k: 'tired', label: 'I am tired' });
      if (F.from < 780 && F.to > 1020) out.push({ k: 'lose', s: 720, e: 1020, title: 'Afternoon gone', label: 'I lose the afternoon' }); else if (F.from < 1080 && F.to > 1140) out.push({ k: 'lose', s: 1020, e: 1440, title: 'Evening gone', label: 'I lose the evening' });
      const ev = F.busy.filter((b) => b.kind === 'event' && !b.work && b.s > F.from).sort((a, b) => (b.e - b.s) - (a.e - a.s))[0]; if (ev) out.push({ k: 'skip', id: ev.id, label: `No ${ev.title}` });
    } else {
      const busy = p.frames.filter((f) => f.used > 0).sort((a, b) => b.used - a.used)[0];
      if (busy) out.push({ k: 'off', day: busy.day, label: `${/^(Today|Tomorrow)$/.test(C.dayWord(busy.day, T)) ? C.dayWord(busy.day, T) : C.WDL[C.dow(busy.day)]} is gone` });
      const next = p.frames.find((f, i) => i > 0 && !f.busy.some((b) => b.work) && C.dow(f.day) !== 0 && f !== busy);
      if (next) out.push({ k: 'shift', day: next.day, s: 540, e: 1020, label: `Extra shift ${C.WDL[C.dow(next.day)]}, 9 to 5` });
      out.push({ k: 'long', x: 1.25, label: 'Everything takes longer' });
    }
    return out;
  }

  /* ---------------------------------------------------------------- the sentences */
  const many = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  function headline(p, today) {
    const n = p.blocks.length, d = p.days[0], word = C.dayWord(d, today);
    if (!p.week) {
      if (!n && p.out.some((x) => !x.wait)) return p.frames[0].free < 15 ? `No free time left ${C.dayWordLc(d, today)}` : 'Nothing fits as it is';
      if (!n) return p.kept.length ? `${word} is planned` : `Nothing to plan ${word === 'Today' || word === 'Tomorrow' ? C.dayWordLc(d, today) : 'for ' + word}`;
      const o = p.out.filter((x) => !x.wait).length; return o ? `${n} of ${n + o} tasks fit` : n === 1 ? 'Your task fits' : `All ${n} tasks fit`;
    }
    const late = p.blocks.filter((b) => b.late).length, o = p.out.filter((x) => !x.wait).length;
    if (!n && !o) return p.kept.length ? 'Your week is planned' : 'Nothing to plan this week';
    if (o) return `${n} of ${n + o} tasks fit`; if (late) return `All ${n} fit, ${late} late`; return n === 1 ? 'Your task fits' : `All ${n} tasks fit`;
  }
  /** the one line for Today / Week, or null when there is nothing useful to say. { t, sub, act, day, week, tone } */
  function line(ctx, slot) {
    const c0 = ready(ctx), T = ctx.today, slip = [...c0.slipped].length, hit = c0.moves.size - slip;
    if (slot && slot.startsWith('week')) {
      const p = planWeek(ctx, ctx.start || T, 7), m = p.blocks.filter((b) => !b.opt).length + p.out.filter((x) => !x.wait).length; if (m < 2) return null;
      const o = p.out.filter((x) => !x.wait).length; return { t: `${m} tasks have no time yet`, sub: o ? `${o} will not fit` : `They fit, ${span(p.work)} of work`, act: 'Plan', week: true, day: p.days[0], tone: o ? 'amber' : '' };
    }
    const p = planDay(ctx, T), m = p.blocks.filter((b) => !b.opt).length, o = p.out.filter((x) => !x.wait).length;
    if (p.frames[0].to - p.frames[0].from >= 30) {
      if (slip) return { t: `${many(slip, 'planned task')} slipped`, sub: o ? `${o} will not fit today` : 'There is still room today', act: 'Fix', day: T, tone: 'amber' };
      if (hit) return { t: `${many(hit, 'planned task')} ${hit === 1 ? 'clashes' : 'clash'} with an event`, sub: 'See where it can go', act: 'Fix', day: T, tone: 'amber' };
      if (o) return { t: `Too much for today by ${many(o, 'task')}`, sub: 'See what fits and what moves', act: 'Plan', day: T, tone: 'amber' };
      if (m >= 2) return { t: `${m} tasks have no time yet`, sub: `They fit, done by ${tm(p.end)}`, act: 'Plan', day: T, tone: '' };
      return null;
    }
    const n = C.addDays(T, 1), q = planDay(ctx, n), k = q.blocks.filter((b) => !b.opt).length + q.out.filter((x) => !x.wait).length;
    return k >= 2 ? { t: `Tomorrow: ${k} tasks have no time yet`, sub: q.out.length ? `${q.blocks.length} fit` : `They fit, done by ${tm(q.end)}`, act: 'Plan', day: n, tone: '' } : null;
  }
  /** the rows to write when he says yes */
  function rows(p) { return p.blocks.concat(p.pushed.filter((x) => x.s != null)).map((b) => ({ id: b.id, day: b.day, start: C.toHm(b.s), end: C.toHm(Math.min(1439, b.e)) })); }
  /** writes it on `tasks`: blocks, the lengths he set, and a new date only for the ones he sent to another day himself. Returns how many */
  function accept(tasks, p, draft, nowMs) {
    const byId = C.byIdMap(tasks), D = draft || {}, n = C.applyBlocks(tasks, rows(p), nowMs);
    for (const id of Object.keys(D.est || {})) { const t = byId.get(id); if (t && !t.done) t.est = D.est[id]; }
    for (const x of p.pushed) { const t = byId.get(x.id); if (!t || t.done) continue; if (x.s == null) t.block = null; if (!t.due || t.due < x.day) { C.hist(t, 'moved', `${t.due || 'no date'} -> ${x.day}`, nowMs); t.due = x.day; if (t.status === 'today' || t.status === 'inbox') t.status = ''; } }
    const inPlan = new Set(rows(p).map((r) => r.id)); for (const id of Object.keys(D.skip || {})) { const t = byId.get(id); if (t && t.block && p.days.includes(t.block.day) && !inPlan.has(id)) t.block = null; }
    return n;
  }
  return { planDay, planWeek, strain, compare, whatIfs, headline, line, rows, accept, pace, session, closedNY, span, tm, lengthOf, ready, frame };
}
export default make;
