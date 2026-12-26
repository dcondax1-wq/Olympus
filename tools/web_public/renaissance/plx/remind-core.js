/* Reminders, the pure half (wave 12-26, p-remind): what rings and when, the calendar file with alarms, what is new since the last file, today as text.
 * No DOM, no storage, no network. C = plancore.js, handed in (never imported here). Tests: tests/test_w26_p-remind.mjs. */
export const LEADS = [[0, 'At the time'], [5, '5 min before'], [10, '10 min before'], [15, '15 min before'], [30, '30 min before'], [60, '1 hour before'], [120, '2 hours before'], [1440, '1 day before'], [-1, 'No alarm']];
export const WEEKS = 12;          // a repeating alarm is written for 12 weeks, so one he deleted here does not ring for ever
export const BLANK = { events: true, tasks: true, due: true, blocks: false, morning: false, evening: false, lead: 15, dueAt: '09:00', morningAt: '', eveningAt: '', own: {}, sent: {}, snooze: {}, seen: {}, notify: false, badge: false, later: '', old: [] };
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), pad = (n) => String(n).padStart(2, '0'), DAYS = ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'], REF = '2024-01-01';
const leadOk = (n) => LEADS.some((x) => x[0] === n), mod = (a, n) => ((a % n) + n) % n;

/** what the phone kept, made safe: anything odd becomes the usual value */
export function norm(x, C) {
  const o = { ...BLANK, own: {}, sent: {}, snooze: {}, seen: {}, old: [] }; if (!isObj(x)) return o;
  for (const k of ['events', 'tasks', 'due', 'blocks', 'morning', 'evening', 'notify', 'badge']) if (typeof x[k] === 'boolean') o[k] = x[k];
  if (leadOk(x.lead) && x.lead >= 0) o.lead = x.lead;
  for (const k of ['dueAt', 'morningAt', 'eveningAt']) if (C.hmOk(x[k])) o[k] = x[k];
  if (C.validDay(x.later)) o.later = x.later;
  if (isObj(x.own)) for (const k of Object.keys(x.own).slice(0, 2000)) if (leadOk(x.own[k])) o.own[k] = x.own[k];
  if (isObj(x.sent)) for (const k of Object.keys(x.sent).slice(0, 3000)) { const s = x.sent[k]; if (isObj(s) && typeof s.s === 'string' && C.validDay(s.u)) o.sent[k] = { s: s.s, q: Number.isInteger(s.q) && s.q >= 0 ? s.q : 0, u: s.u, a: Number.isFinite(s.a) ? s.a : 0, t: C.clip(s.t, 120), w: C.clip(s.w, 60) }; }
  if (Array.isArray(x.old)) o.old = x.old.filter((s) => isObj(s) && C.validDay(s.u) && C.clip(s.t, 2)).slice(-30).map((s) => ({ t: C.clip(s.t, 120), w: C.clip(s.w, 60), u: s.u, a: Number.isFinite(s.a) ? s.a : 0 }));
  for (const f of ['snooze', 'seen']) if (isObj(x[f])) for (const k of Object.keys(x[f]).slice(0, 500)) if (Number.isFinite(x[f][k])) o[f][k] = x[f][k];
  return o;
}

/* ------------------------------------------------------------------ the rules of a repeat, as the calendar writes them */
function ruleOf(f, n, day, x, C) {
  const [, m, d] = day.split('-').map(Number), N = n > 1 ? `;INTERVAL=${n}` : '';
  if (f === 'day') return `FREQ=DAILY${N}`;
  if (f === 'week') { const wd = x.wd && x.wd.length ? x.wd : [C.dow(day)]; return `FREQ=WEEKLY${N};WKST=MO;BYDAY=${wd.map((i) => DAYS[i]).join(',')}`; }
  /* a task on the 31st falls on the last day of a shorter month; an event on the 31st skips that month, as the planner shows them */
  const dom = x.dom || d, by = x.clamp && dom > 28 ? `BYMONTHDAY=${Array.from({ length: dom - 27 }, (_, i) => 28 + i).join(',')};BYSETPOS=-1` : `BYMONTHDAY=${dom}`;
  return f === 'month' ? `FREQ=MONTHLY${N};${by}` : `FREQ=YEARLY${N};BYMONTH=${m};${by}`;
}
/** every 2nd week: which of the two; part of what makes a repeat "the same" */
function phase(f, n, day, C) { if (n < 2) return ''; const [y, m] = day.split('-').map(Number); return '/' + (f === 'day' ? mod(C.daysBetween(REF, day), n) : f === 'week' ? mod(C.daysBetween(REF, C.weekStart(day)) / 7, n) : f === 'month' ? mod(y * 12 + m, n) : mod(y, n)); }
const EV = { daily: ['day', 1], weekdays: ['week', 1, [1, 2, 3, 4, 5]], weekly: ['week', 1], biweekly: ['week', 2], monthly: ['month', 1], yearly: ['year', 1] };

/** the next day on or after `from` the entry falls on ('' = none within 13 months) */
export function nextDay(e, from, C) {
  if (!e.rule) return e.day >= from ? e.day : '';
  if (e.kind === 'event') { let d = e.day > from ? e.day : from; for (let i = 0; i < 400; i++, d = C.addDays(d, 1)) if (C.occursOn(e.src, d)) return d; return ''; }
  let d = e.day, i = 0; while (d && d < from && i++ < 5000) d = e.rec ? C.nextDue(e.rec, d) : C.addDays(d, 1); return d >= from ? d : '';
}
/** the days between from and to it falls on */
export function daysOf(e, from, to, C) { const out = []; let d = nextDay(e, from, C); while (d && d <= to && out.length < 400) { out.push(d); if (!e.rule) break; d = nextDay(e, C.addDays(d, 1), C); } return out; }

/** everything that can ring, one entry for each thing (a repeat is one entry): { uid, kind, id, title, day, start, mins, rule, lead, sig } */
export function entries(st, tasks, P, C, today) {
  const out = [], add = (e) => { const own = P.own[e.uid]; e.lead = own != null ? own : e.lead; e.sig = [e.title, e.rule ? e.rule + e.ph : e.day, e.start, e.mins, e.lead, e.loc || '', (e.ex || []).join(), e.end || ''].join('|'); out.push(e); };
  if (P.events) for (const v of st.events) {
    if (!v.start) continue; const r = EV[v.repeat], a = C.toMin(v.start), e = { uid: v.id, kind: 'event', id: v.id, src: v, title: v.title, day: v.day, start: v.start, mins: v.end ? C.toMin(v.end) - a : 60, lead: v.remind > 0 ? v.remind : P.lead, loc: v.loc, ex: v.ex, end: v.until, rule: r ? ruleOf(r[0], r[1], v.day, { wd: r[2] }, C) : '', ph: r ? phase(r[0], r[1], v.day, C) : '' };
    if (nextDay(e, today, C)) add(e);
  }
  for (const t of tasks) {
    if (t.done || t.status === 'someday') continue; const rec = t.recur, on = t.time ? P.tasks : P.due;
    if (on && t.due && (rec || t.due >= today)) add({ uid: t.id, kind: t.time ? 'task' : 'due', id: t.id, title: t.text, day: t.due, start: t.time || '', mins: t.est || 15, lead: 0, rec, rule: rec ? ruleOf(rec.f, rec.n, t.due, { wd: rec.wd, dom: rec.dom, clamp: true }, C) : '', ph: rec ? phase(rec.f, rec.n, t.due, C) : '' });
    if (P.blocks && t.block && t.block.day >= today && !(t.time && t.due === t.block.day)) add({ uid: t.id + '-b', kind: 'block', id: t.id, title: t.text, day: t.block.day, start: t.block.start, mins: C.toMin(t.block.end) - C.toMin(t.block.start), lead: 0, rule: '', ph: '' });
  }
  if (P.due) for (const g of st.goals) if (g.deadline >= today && !g.done && !g.archived) add({ uid: g.id + '-g', kind: 'goal', id: g.id, title: 'Goal deadline: ' + g.title, day: g.deadline, start: '', mins: 15, lead: 0, rule: '', ph: '' });
  const T = times(st, P, C);
  if (P.morning) add({ uid: 'plan-the-day', kind: 'rhythm', id: '', title: 'Plan the day', day: today, start: T.morning, mins: 10, lead: 0, rule: 'FREQ=DAILY', ph: '' });
  if (P.evening) add({ uid: 'close-the-day', kind: 'rhythm', id: '', title: 'Close the day', day: today, start: T.evening, mins: 10, lead: 0, rule: 'FREQ=DAILY', ph: '' });
  return out;
}
/** the morning and evening nudge: his own time, else the day he set in the planner */
export const times = (st, P, C) => ({ morning: P.morningAt || st.prefs.wake, evening: P.eveningAt || C.toHm(Math.max(0, C.toMin(st.prefs.sleep) - 60)) });

/** when it rings, in ms. "1 day before" is the same time the day before, also over a clock change (a day is then 23 or 25 hours) */
const ringAt = (e, day, lead, P, C, epoch) => { const hm = e.start || P.dueAt; return lead === 1440 ? epoch(C.addDays(day, -1), hm) : epoch(day, hm) - lead * 6e4; };
/** the first day on or after `from` whose moment is still ahead ('' = no file can ring it any more) */
function aheadDay(e, from, now, P, C, epoch) { const d = nextDay(e, from, C); return !d || epoch(d, e.start || P.dueAt) > now.ms ? d : e.rule ? nextDay(e, C.addDays(d, 1), C) : ''; }

/** the single rings from today on, soonest first: { key, e, day, startMs, at } (at = when it rings; a quiet one has at 0). epoch(day, hm) = this phone's clock */
export function coming(list, P, C, epoch, today, days) {
  const out = [], to = C.addDays(today, days);
  for (const e of list) for (const d of daysOf(e, today, to, C)) { const s = epoch(d, e.start || P.dueAt); out.push({ key: `${e.uid}@${d}`, e, day: d, startMs: s, at: e.lead < 0 ? 0 : ringAt(e, d, e.lead, P, C, epoch) }); }
  return out.sort((a, b) => a.startMs - b.startMs || a.key.localeCompare(b.key));
}

/* ------------------------------------------------------------------ the calendar file */
const esc = (s) => String(s || '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/([,;])/g, '\\$1').replace(/[\u0000-\u0008\u000b-\u001f\u007f]|[\ud800-\udbff](?![\udc00-\udfff])/g, '');   // the last: half an emoji, where a long name was cut
/** lines of 75 bytes at most, never through the middle of a letter */
export function foldLine(s) {
  const out = []; let cur = '', n = 0;
  for (const ch of s) { const c = ch.codePointAt(0), b = c < 128 ? 1 : c < 2048 ? 2 : c < 65536 ? 3 : 4; if (n + b > (out.length ? 74 : 75)) { out.push(cur); cur = ''; n = 0; } cur += ch; n += b; }
  out.push(cur); return out.join('\r\n ');
}
const ymd = (d) => d.replace(/-/g, ''), at = (d, hm) => `${ymd(d)}T${hm.replace(':', '')}00`, utc = (ms) => new Date(ms).toISOString().replace(/[-:]|\.\d+/g, '');

/** what is new, changed or running out since the last file, and what was in it and is gone here */
export function diff(list, P, C, now, epoch) {
  const today = now.day, live = (s) => s.u >= today && (!s.a || s.a > now.ms);   // a: the moment a single alarm rings; one that has rung is no worry
  const fresh = [], changed = [], renew = [], same = [], old = [], seen = new Set(), soon = C.addDays(today, 7);
  for (const e of list) {
    if (e.lead < 0) continue; const s = P.sent[e.uid]; if (!aheadDay(e, today, now, P, C, epoch)) { if (s && s.s === e.sig) seen.add(e.uid); continue; }   // no file can ring it; moved there after a file, its old alarm is named below
    seen.add(e.uid);
    if (!s) fresh.push(e); else if (s.s !== e.sig) { changed.push(e); }
    else if (e.rule && s.u < soon && nextDay(e, C.addDays(s.u, 1), C)) renew.push(e); else same.push(e);
  }
  for (const k of Object.keys(P.sent)) if (!seen.has(k) && live(P.sent[k])) old.push({ uid: k, t: P.sent[k].t, w: P.sent[k].w });
  for (const s of P.old) if (live(s)) old.push({ uid: '', t: s.t, w: s.w });
  return { fresh, changed, renew, same, old, todo: [...fresh, ...changed, ...renew] };
}
/** entries -> { text, n, sent } : the file, how many are in it, and the store's new `sent`. Times are the phone's own, so they stay right on a trip */
export function makeIcs(list, P, C, now, epoch) {
  const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Olympus//Planner alarms//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:Planner'], sent = { ...P.sent }, old = P.old.filter((s) => s.u >= now.day), stamp = utc(now.ms); let n = 0;
  for (const e of list) {
    if (e.lead < 0) continue; const was = P.sent[e.uid], again = was && was.s === e.sig && e.rule && was.u < C.addDays(now.day, 7);
    const day = aheadDay(e, again && was.u >= now.day ? C.addDays(was.u, 1) : now.day, now, P, C, epoch); if (!day) continue;
    let until = day; if (e.rule) { until = C.addDays(now.day, WEEKS * 7 + (again ? 7 : 0)); if (e.end && e.end < until) until = e.end; if (until < day) until = day; }   // a yearly one further off: its next day
    const q = was && was.s !== e.sig ? was.q + 1 : was ? was.q : 0, uid = again ? `${e.uid}-${ymd(day)}` : e.uid, lead = !e.rule && ringAt(e, day, e.lead, P, C, epoch) <= now.ms ? 0 : e.lead, ring = ringAt(e, day, lead, P, C, epoch), V = [];
    /* minutes from its start (from midnight for an all-day one). A single one counts the real minutes of that day, so a clock change does not move it */
    const trig = e.start ? (e.rule ? -lead : Math.round((ring - epoch(day, e.start)) / 6e4)) : e.rule ? C.toMin(P.dueAt) - lead : Math.round((ring - epoch(day, '00:00')) / 6e4);
    V.push('BEGIN:VEVENT', `UID:${uid}@olympus-planner`, `DTSTAMP:${stamp}`, `SEQUENCE:${q}`, `SUMMARY:${esc(e.title)}`);
    if (e.start) V.push(`DTSTART:${at(day, e.start)}`, `DURATION:PT${Math.max(5, e.mins)}M`); else V.push(`DTSTART;VALUE=DATE:${ymd(day)}`, `DTEND;VALUE=DATE:${ymd(C.addDays(day, 1))}`);
    if (e.rule) V.push(`RRULE:${e.rule};UNTIL=${e.start ? at(until, '23:59') : ymd(until)}`);
    if (e.rule && e.ex) for (const x of e.ex) if (x >= day && x <= until) V.push(e.start ? `EXDATE:${at(x, e.start)}` : `EXDATE;VALUE=DATE:${ymd(x)}`);
    if (e.loc) V.push(`LOCATION:${esc(e.loc)}`);
    V.push('TRANSP:' + (e.kind === 'event' || e.kind === 'block' ? 'OPAQUE' : 'TRANSPARENT'));
    V.push('BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${esc(e.title)}`, `TRIGGER:${trig ? `${trig < 0 ? '-' : ''}PT${Math.abs(trig)}M` : 'PT0S'}`, 'END:VALARM', 'END:VEVENT');
    if (q > (was ? was.q : 0) && was.u >= now.day && (!was.a || was.a > now.ms)) old.push({ t: was.t, w: was.w, u: was.u, a: was.a });   // not every calendar replaces it: he is told what to look for
    L.push(...V); n++; sent[e.uid] = { s: e.sig, q, u: until, a: e.rule ? 0 : ring, t: e.title, w: `${C.dayShort(day)}${e.start ? ', ' + C.fmtTime(e.start) : ''}` };
  }
  L.push('END:VCALENDAR'); for (const k of Object.keys(sent)) if (sent[k].u < C.addDays(now.day, -14)) delete sent[k];
  return { text: L.map(foldLine).join('\r\n') + '\r\n', n, sent, old: old.slice(-30) };
}

/* ------------------------------------------------------------------ what needs him now (the card on Today) */
/** rings that have come and are not dealt with: an event until 10 minutes in, everything else with a time for 2 hours (a due day is on the task list already). A snoozed one comes back at its time */
export function ringing(rings, P, nowMs) {
  return rings.filter((r) => { if (!r.at) return false; const z = P.snooze[r.key]; if (z) return nowMs >= z && nowMs < z + 72e5; if (P.seen[r.key] || !r.e.start) return false; return nowMs >= r.at && nowMs < (r.e.kind === 'event' ? r.startMs + 6e5 : r.startMs + 72e5); });
}
/** the ones whose moment lies in (from, to]: a snooze or the ring itself */
export const dueNow = (rings, P, from, to) => rings.filter((r) => { const t = P.snooze[r.key] || (P.seen[r.key] ? 0 : r.at); return t > from && t <= to; });
export function tidy(P, nowMs) { const f = (o) => Object.fromEntries(Object.entries(o).filter(([, t]) => t > nowMs - 2 * 864e5)); return { ...P, snooze: f(P.snooze), seen: f(P.seen) }; }
export function inWords(ms) { const m = Math.round(ms / 6e4); if (m <= 0) return m > -1 ? 'now' : m > -60 ? `${-m} min ago` : `${Math.round(-m / 60)} h ago`; if (m < 60) return `in ${m} min`; const h = Math.floor(m / 60), r = m % 60; if (h < 24) return `in ${h} h${r && h < 6 ? ` ${r} min` : ''}`; const d = Math.round(h / 24); return `in ${d} day${d === 1 ? '' : 's'}`; }

/** today in a few lines, for a picture, a note or a message: { title, sub, rows: [{ time, text }], more, left } */
export function dayCard(st, tasks, C, today, nowMin, max) {
  const rows = [], n = max || 8;
  for (const e of C.expand(st.events, today, today)) if (!e.start || C.toMin(e.end || e.start) >= nowMin) rows.push({ k: e.start || '', time: e.start ? C.fmtTime(e.start) : 'All day', text: e.title });
  const open = tasks.filter((t) => C.isToday(t, today) || C.isOverdue(t, today)).sort(C.sortTasks);
  for (const t of open) { const s = t.due === today && t.time ? t.time : t.block && t.block.day === today ? t.block.start : ''; rows.push({ k: s || '99', time: s ? C.fmtTime(s) : '', text: t.text, task: true }); }
  rows.sort((a, b) => a.k.localeCompare(b.k));
  return { title: C.dayLong(today), sub: C.dayFocusOf(st, today), rows: rows.slice(0, n).map(({ time, text, task }) => ({ time, text, task: !!task })), more: Math.max(0, rows.length - n), left: open.length };
}
export const cardText = (d) => [d.title, d.sub, '', ...d.rows.map((r) => (r.time ? r.time + '  ' : '- ') + r.text), d.more ? `and ${d.more} more` : ''].filter((x, i) => x || i === 2).join('\n').trim();
/** the quick chips under "Remind me": [label, day, hm] that lie ahead of now */
export function quick(now, C) {
  const plus = (m) => { const t = now.min + m, d = t >= 1440 ? C.addDays(now.day, 1) : now.day; return [d, C.toHm(t)]; }, five = (m) => Math.ceil((now.min + m) / 5) * 5 - now.min, tom = C.addDays(now.day, 1), out = [['In 15 min', ...plus(15)], ['In 1 hour', ...plus(five(60))]];
  if (now.min < 18 * 60 - 30) out.push(['Tonight 6 PM', now.day, '18:00']); else if (now.min < 20 * 60 + 30) out.push(['Tonight 9 PM', now.day, '21:00']);
  out.push(['Tomorrow 9 AM', tom, '09:00']); if (out.length < 4) out.push(['Tomorrow noon', tom, '12:00']);
  return out;
}
export const countWord = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
