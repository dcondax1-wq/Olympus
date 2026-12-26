/* RUN THE AGENCY, the thinking part (lane a-ops, 2026-12-26). Pure: no page, no storage. tests/test_w26_a_ops.mjs checks it.
   A client = {id, name, pkg, extras: [service ids], start: 'YYYY-MM-DD', done: {key: 1}}. The work comes from services.json. */
export const pad = n => String(n).padStart(2, '0');
export const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const month = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
export const hm = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}`;

/** The services this client pays for: the package's own, then the extras he sold. */
export function mine(services, c) { return services.filter(s => s.in.includes(c.pkg) || (c.extras || []).includes(s.id)); }

/** Everything between "yes" and live, in order. Each service ends with its gate: one task, several lines to be true. */
export function launch(services, c) {
  const out = [];
  for (const s of mine(services, c)) {
    s.steps.forEach((x, i) => { if (!x.every) out.push({ key: `${s.id}.${i}`, svc: s, kind: 'step', t: x.t, min: x.min, who: x.who }); });
    out.push({ key: `${s.id}.gate`, svc: s, kind: 'gate', t: `Check ${s.title.toLowerCase().replace(/^google business/, 'Google Business')} before they see it`, min: 0, who: 'you', lines: [...s.check, ...s.gate] });
  }
  return out;
}

/** The month's work, week steps once a week and only when their week has begun. Keys carry the month, so each month starts clean. */
export function monthly(services, c, now) {
  const m = month(now), week = Math.min(4, Math.ceil(now.getDate() / 7)), out = [];
  for (const s of mine(services, c)) s.steps.forEach((x, i) => {
    if (x.every === 'month') out.push({ key: `${s.id}.${i}@${m}`, svc: s, kind: 'month', t: x.t.replace(/^Each month: ?/, '').replace(/^./, a => a.toUpperCase()), min: x.min, who: x.who });
    if (x.every === 'week') for (let w = 1; w <= week; w++) out.push({ key: `${s.id}.${i}@${m}.${w}`, svc: s, kind: 'month', t: x.t.replace(/^Each week: ?/, '').replace(/^./, a => a.toUpperCase()) + (week > 1 ? ` (week ${w})` : ''), min: x.min, who: x.who });
  });
  return out;
}

/** Where one client stands: what is next, how much time is left. Live = every launch task is done. */
export function status(services, c, now) {
  const d = c.done || {}, a = launch(services, c), live = a.every(t => d[t.key]);
  const list = live ? monthly(services, c, now) : a, open = list.filter(t => !d[t.key]);
  return { live, list, next: open[0] || null, left: open.reduce((s, t) => s + t.min, 0), done: list.length - open.length, of: list.length };
}

/** One light per service: 0 to 1. */
export function lights(services, c, now) {
  const st = status(services, c, now), d = c.done || {};
  return mine(services, c).map(s => { const l = st.list.filter(t => t.svc.id === s.id); return { s, part: l.length ? l.filter(t => d[t.key]).length / l.length : 1 }; });
}

/** Days from the start to the promised date (7 in the price book for the Starter site), or null when no date was promised. */
export function due(c, days, now) {
  if (!days || !c.start) return null;
  const e = new Date(c.start + 'T12:00:00'); e.setDate(e.getDate() + days);
  const n = new Date(iso(now) + 'T12:00:00');
  return { date: e, left: Math.round((e - n) / 864e5) };
}

/** The client who needs him first: not live with the nearest date, then live with work left this month. */
export function first(services, clients, now) {
  const r = clients.map(c => ({ c, st: status(services, c, now) })).filter(x => x.st.next);
  r.sort((a, b) => a.st.live - b.st.live || String(a.c.start).localeCompare(String(b.c.start)) || a.c.name.localeCompare(b.c.name));
  return r[0] ? r[0].c : clients[0] || null;
}

/** What a package takes and brings: minutes from the steps, dollars from the price book's copy. */
export function worth(services, id, price) {
  const l = services.filter(s => s.in.includes(id)), f = l.reduce((a, s) => a + s.first, 0), m = l.reduce((a, s) => a + s.monthly, 0);
  return { first: f, monthly: m, setup: price ? price.price : null, fee: price ? price.monthly : null };
}

/** A file from his computer: the intake file or deliver.json. Returns a client or throws a plain sentence. */
export function fromFile(text, now) {
  let j; try { j = JSON.parse(text); } catch (e) { throw new Error('That is not an intake file.'); }
  const name = String(j.name || j.client || '').trim();
  if (!name) throw new Error('There is no business name in that file.');
  const pkg = { growth: 'callengine', pro: 'signature3d' }[j.package] || j.package;
  return make(name, ['starter', 'callengine', 'signature3d'].includes(pkg) ? pkg : 'starter', /^\d{4}-\d\d-\d\d$/.test(j.start || '') ? j.start : iso(now));
}
export function make(name, pkg, start) { return { id: 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), name: name.slice(0, 80), pkg, extras: [], start, done: {} }; }
