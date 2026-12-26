/* FOCUS, the pure part (w26 p-focus): no DOM, no storage, every moment passed in. Tested by tests/test_w26_p-focus.mjs.
 * There is ONE timer (st.timer) and ONE history (st.focus), both in plancore's shapes, shared with planlife.js, Analytics and Reviews.
 * The timer is two numbers (endsAt, or `left` while paused), so a locked phone, a closed tab or a reload never changes what it says. */
export const MIN = 60000;
export const LENS = [25, 50, 90];
export const SCORE = { need: 5, last: 10, days: 30 };
const pad = (n) => String(n).padStart(2, '0');

/* ------------------------------------------------------------------ the timer */
export const planMs = (tm) => Math.max(1, tm.plan) * MIN;
/** ms left: from the clock while it runs, frozen while paused; a clock set back never shows more than the plan */
export const leftMs = (tm, ms) => Math.min(planMs(tm), Math.max(0, tm.endsAt ? tm.endsAt - ms : tm.left));
export const doneMs = (tm, ms) => planMs(tm) - leftMs(tm, ms);
export const isOver = (tm, ms) => !!tm && !!tm.endsAt && tm.endsAt <= ms;
export const clock = (ms) => { const s = Math.ceil(Math.max(0, ms) / 1000), h = Math.floor(s / 3600); return h ? `${h}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}` : `${Math.floor(s / 60)}:${pad(s % 60)}`; };
export const cleanMins = (v) => { const n = Math.round(Number(v)); return n >= 5 && n <= 180 ? n : 0; };
export function newTimer(o, ms) {
  const mins = Math.max(1, Math.round(o.mins)), brk = o.phase === 'break';
  return { start: ms, endsAt: ms + mins * MIN, left: 0, plan: mins, task: brk ? '' : o.task || '', objective: brk ? '' : String(o.objective || '').slice(0, 160), notes: '', distractions: [], phase: brk ? 'break' : 'work' };
}
export function pause(tm, ms) { if (tm.endsAt) { tm.left = Math.max(1, leftMs(tm, ms)); tm.endsAt = 0; } return tm; }
export function resume(tm, ms) { if (!tm.endsAt) { tm.endsAt = ms + tm.left; tm.left = 0; } return tm; }
/** more time: the plan grows with it, so the history says what was really set out */
export function extend(tm, mins) { if (tm.plan + mins > 180) return false; tm.plan += mins; if (tm.endsAt) tm.endsAt += mins * MIN; else tm.left += mins * MIN; return true; }

/* ------------------------------------------------------------------ the end of a session */
export const sessionId = (tm) => 'f' + Math.round(tm.start).toString(36);
/** the finished (or stopped) session in plancore's shape; null for a break or under a minute */
export function toSession(tm, ms, o) {
  if (!tm || tm.phase === 'break') return null;
  const full = isOver(tm, ms), mins = full ? tm.plan : Math.round(doneMs(tm, ms) / MIN);
  if (!full && doneMs(tm, ms) < MIN) return null;
  return { id: sessionId(tm), task: tm.task, title: (o && o.title) || tm.objective || 'Focus session', objective: tm.objective, start: tm.start, end: full ? tm.endsAt : ms, plan: tm.plan, mins,
    full, outcome: '', notes: tm.notes || '', distractions: (tm.distractions || []).slice(0, 30) };
}
/** put it in the history once: a second page, a reload or a double tap finds it there already */
export function record(list, s) { if (!s || list.some((x) => x.id === s.id || (!x.imported && x.start === s.start))) return false; list.push(s); return true; }

/* ------------------------------------------------------------------ what to work on next */
/** minutes until the next thing with a fixed time, and what is on right now */
export function room(C, st, tasks, day, min) {
  let on = null, next = 1440, nextName = '';
  const take = (s, e, name, soft) => { if (s <= min && e > min) { if (!soft) on = on || name; } else if (s > min && s < next) { next = s; nextName = name; } };
  for (const e of C.expand(st.events, day, day)) if (e.start) { const s = C.toMin(e.start); take(s, e.end ? C.toMin(e.end) : s + 60, e.title, e.cal === 'focus'); }
  for (const f of C.fixedOn(st.prefs.fixed, day)) take(f.s, f.e, f.label);
  for (const t of tasks) if (!t.done && t.due === day && t.time) { const s = C.toMin(t.time); take(s, s + (t.est || 15), t.text); }
  return { on, mins: next - min, nextName };
}
/** the next task worth a focus session: the one planned for now, then his one focus and his top 3, then the planner's own suggestion. Never one with its own
 *  clock time, one that waits on something, or a job under 15 minutes. */
export function nextTask(C, st, tasks, day, min) {
  const by = C.byIdMap(tasks), ok = (t) => t && !t.done && !t.time && t.status !== 'waiting' && t.status !== 'someday' && !C.blockers(t, by).length && !(t.est && t.est < 15);
  const free = (t) => ok(t) && !(t.block && (t.block.day > day || (t.block.day === day && C.toMin(t.block.end) > min)));   // it has its own time still to come
  const blk = tasks.find((t) => ok(t) && t.block && t.block.day === day && C.toMin(t.block.start) <= min && C.toMin(t.block.end) > min);
  if (blk) return blk;
  const f = C.dayFocusOf(st, day).toLowerCase(), mine = f && tasks.find((t) => free(t) && t.text.toLowerCase() === f); if (mine) return mine;
  for (const p of C.dayTop3(st, tasks, day)) { const t = p.task && by.get(p.task); if (!p.done && free(t)) return t; }
  const sg = C.suggestFocus(st, tasks.filter(free), day, ''), sgt = sg && by.get(sg.task); if (free(sgt)) return sgt;   // the same one Today suggests, so the page never says two things
  const L = C.lists(tasks, day), due = [...L.overdue, ...L.today].filter(free);
  return due.sort((a, b) => C.score(b, day) - C.score(a, day) || a.created - b.created)[0] || null;
}
/** the one line on Today when no timer runs: { task, mins, why } or null (nothing to do, something is on now, or no room before the next thing) */
export function offer(C, st, tasks, day, min, prefer) {   // prefer: the task he was on before the break
  const p = prefer && tasks.find((x) => x.id === prefer && !x.done), t = p || nextTask(C, st, tasks, day, min); if (!t) return null;
  const r = room(C, st, tasks, day, min); if (r.on) return null;
  const want = cleanMins(st.prefs.pomo) || 25, mins = r.mins >= want ? want : Math.floor(r.mins / 5) * 5;
  if (mins < 10) return null;
  return { task: t, mins, why: mins < want ? `${mins} min fit before ${r.nextName}` : '' };
}

/* ------------------------------------------------------------------ the numbers (each one says how it is made) */
export const real = (list) => list.filter((s) => !s.imported);
export const counted = (s) => s.full || s.outcome === 'done';
const credit = (s) => (counted(s) ? s.plan : Math.min(s.plan, s.mins));
/** FOCUS SCORE: of the minutes he set out to do in his last 10 sessions (30 days), the share he did. A session that ran to the end, or
 *  ended because the task was done, counts whole. No score under 5 sessions. */
export function score(list, ms) {
  const S = real(list).filter((s) => ms - s.start < SCORE.days * 864e5 && s.start <= ms).sort((a, b) => a.start - b.start), a = S.slice(-SCORE.last), b = S.slice(-2 * SCORE.last, -SCORE.last);
  const of = (x) => { const plan = x.reduce((n, s) => n + s.plan, 0), did = x.reduce((n, s) => n + credit(s), 0); return { plan, did, pct: plan ? Math.round((did / plan) * 100) : 0 }; };
  const n = a.length; if (n < SCORE.need) return { n, need: SCORE.need - n, pct: null };
  return { n, need: 0, ...of(a), finished: a.filter(counted).length, before: b.length >= SCORE.need ? { n: b.length, pct: of(b).pct } : null };
}
/** days in a row with a finished session; one missed day is forgiven, never two (the rule of the habits), today not done yet breaks nothing */
export function streak(C, list, today) {
  const days = new Set(real(list).filter(counted).map((s) => C.dayOf(new Date(s.start)))), did = (d) => days.has(d);
  let d = did(today) ? today : C.addDays(today, -1), gap = 0, n = 0, forgiven = 0, held = 0;
  for (let i = 0; i < 1000; i++, d = C.addDays(d, -1)) { if (did(d)) { n++; gap = 0; forgiven += held; held = 0; } else { if (++gap >= 2) break; held = 1; } }
  if (!n) forgiven = 0;
  const y1 = C.addDays(today, -1);
  return { n, forgiven, today: did(today), risk: n > 0 && !did(today) && !did(y1) };
}
export function dayTotal(C, list, day) { const S = real(list).filter((s) => C.dayOf(new Date(s.start)) === day); return { n: S.length, mins: S.reduce((a, s) => a + s.mins, 0) }; }
/** the last n days up to today: finished sessions only */
export function lastDays(C, list, today, n) {
  const S = real(list).filter(counted).map((s) => [C.dayOf(new Date(s.start)), s.mins]), days = [];
  for (let k = n - 1; k >= 0; k--) { const d = C.addDays(today, -k); days.push({ d, mins: S.reduce((a, x) => a + (x[0] === d ? x[1] : 0), 0) }); }
  return { days, mins: days.reduce((a, x) => a + x.mins, 0), sessions: S.filter((x) => x[0] >= days[0].d && x[0] <= today).length };
}
/** the break that fits: his own after a short session, 10 after 50, 20 after 90 */
export const breakFor = (mins, brk) => (mins >= 80 ? 20 : mins >= 45 ? 10 : cleanBrk(brk));
const cleanBrk = (b) => { const n = Math.round(Number(b)); return n >= 1 && n <= 60 ? n : 5; };

/* ------------------------------------------------------------------ the ring: one grain of light per second */
/** the grains' places: 4 floats each = angle (0..1 of the turn), offset across the band (-1..1), where it drifts before its second (0..1), seed */
export function grains(n, seed) {
  const r = rng(seed || 7), out = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { const g = (r() + r() + r()) / 1.5 - 1; out[i * 4] = i / n; out[i * 4 + 1] = g; out[i * 4 + 2] = r(); out[i * 4 + 3] = r(); }
  return out;
}
export function rng(a) { let s = a >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/* ------------------------------------------------------------------ the sounds: made here, no file, no network */
export const SOUNDS = [['', 'Off'], ['rain', 'Rain'], ['waves', 'Waves'], ['brown', 'Deep noise'], ['hum', 'Warm hum']];
/** one seamless loop of `secs` seconds at `rate`, peak under 0.9; the end is folded into the start, so the seam cannot click */
export function loop(kind, rate, secs, seed) {
  const n = Math.floor(rate * secs), f = Math.floor(rate * Math.min(1, secs / 4)), N = n + f, x = new Float32Array(N), r = rng(seed || 11), w = () => r() * 2 - 1;
  if (kind === 'hum') {   // whole cycles in the loop, so it closes by itself
    const parts = [[55, .5], [82.5, .32], [110, .26], [165, .12], [220, .07], [277.2, .035]];
    for (const [hz, a] of parts) { const k = Math.round(hz * secs), beat = 1 + Math.floor(r() * 3), ph = r() * 6.283; for (let i = 0; i < N; i++) { const t = i / n; x[i] += a * Math.sin(6.283185 * k * t + ph) * (.72 + .28 * Math.sin(6.283185 * beat * t + ph)); } }
  } else {
    let b = 0, lp = 0, hp = 0;
    for (let i = 0; i < N; i++) {
      const v = w(); b = (b + .02 * v) / 1.02;
      if (kind === 'brown') { x[i] = b * 3.2; continue; }
      lp += (v - lp) * (kind === 'rain' ? .42 : .16); hp += (lp - hp) * .03; const hiss = lp - hp;
      if (kind === 'waves') { const t = i / n, u = .5 - .5 * Math.cos(6.283185 * 2 * t), m = .5 - .5 * Math.cos(6.283185 * 3 * t + 1); x[i] = hiss * (.12 + .8 * u * u * u) + b * (1.1 + 1.6 * m); } else x[i] = hiss * .5 + b * .55;
    }
    if (kind === 'rain') for (let d = 0, D = Math.round(secs * 46); d < D; d++) {   // drops: short falling pings, near and far
      const at = Math.floor(r() * (N - rate * .06)), hz = 900 + r() * 3400, a = .05 + .22 * r() * r(), len = Math.floor(rate * (.006 + .03 * r()));
      for (let i = 0; i < len; i++) { const e = 1 - i / len; x[at + i] += a * e * e * Math.sin((6.283185 * hz * (1 - .25 * (i / len)) * i) / rate) * Math.min(1, i / 12); }
    }
  }
  const out = new Float32Array(n); let pk = 0;
  for (let i = 0; i < n; i++) { const k = i < f ? i / f : 1; out[i] = i < f && kind !== 'hum' ? x[i] * Math.sqrt(k) + x[n + i] * Math.sqrt(1 - k) : x[i]; pk = Math.max(pk, Math.abs(out[i])); }
  const g = pk ? .85 / pk : 1; for (let i = 0; i < n; i++) out[i] *= g;
  return out;
}
