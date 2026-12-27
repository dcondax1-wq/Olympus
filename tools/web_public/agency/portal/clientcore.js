// THE CLIENT SIDE'S BRAIN: project steps and dates, files, monthly numbers, renewals, the private link. Pure functions, no page, no network
// (tests/test_w26_a-portal.mjs). Prices and terms come in as `book` (book.json, written from the price book by agency/client_book.py).
// Nothing here guesses: a number nobody typed is null and shows as "not entered", never as 0.
import { toIntake } from '../intake/intakecore.js?v=1';

const DAY = 864e5;
export const isDay = (s) => /^\d{4}-\d\d-\d\d$/.test(s || '') && !isNaN(Date.parse(s + 'T12:00:00Z')) && new Date(s + 'T12:00:00Z').toISOString().slice(0, 10) === s;
export const isMonth = (s) => /^\d{4}-(0[1-9]|1[0-2])$/.test(s || '');
const at = (s) => Date.parse(s + 'T12:00:00Z');
const iso = (t) => new Date(t).toISOString().slice(0, 10);
export const today = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const addDays = (s, n) => iso(at(s) + n * DAY);
export const daysTo = (from, to) => Math.round((at(to) - at(from)) / DAY);
export function addMonths(s, n) {   // Jan 31 + 1 month = the last day of February
  const [y, m, d] = s.split('-').map(Number), last = new Date(Date.UTC(y, m - 1 + n + 1, 0, 12)).getUTCDate();
  return iso(Date.UTC(y, m - 1 + n, Math.min(d, last), 12));
}
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const niceDay = (s, year) => (isDay(s) ? `${MON[+s.slice(5, 7) - 1].slice(0, 3)} ${+s.slice(8)}${year ? ', ' + s.slice(0, 4) : ''}` : '');
export const weekDay = (s) => (isDay(s) ? ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(at(s)).getUTCDay()] + ' ' + niceDay(s) : '');
export const niceMonth = (m, short) => (isMonth(m) ? (short ? MON[+m.slice(5) - 1].slice(0, 3) : `${MON[+m.slice(5) - 1]} ${m.slice(0, 4)}`) : '');
export const prevMonth = (m, n = 1) => { const t = +m.slice(0, 4) * 12 + (+m.slice(5) - 1) - n; return `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, '0')}`; };
export const usd = (x) => '$' + Number(x).toLocaleString('en-US', Number.isInteger(+x) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const plural = (n, one, many) => `${Number(n).toLocaleString('en-US')} ${n === 1 ? one : many}`;
const cut = (v, n) => String(v == null ? '' : v).replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, n);
/** http(s) links only: a link typed or received never runs anything */
export function safeUrl(u) {
  u = cut(u, 500); if (!u) return '';
  if (!/^[a-z][a-z0-9+.-]*:/i.test(u)) u = 'https://' + u;
  try { const x = new URL(u); return (x.protocol === 'https:' || x.protocol === 'http:') && x.hostname.includes('.') && !x.username ? x.href : ''; } catch { return ''; }
}

// ---------------------------------------------------------------------------------------------- packages
export const pkgOf = (book, id) => (book.packages || []).find((p) => p.id === id) || (book.packages || [])[0];
export function money(p, book) {
  const k = pkgOf(book, p.pkg);
  if (p.pay === 'no_upfront' && k.id === 'starter') return { plan: 'no_upfront', name: k.name, first: book.no_upfront.monthly, last: 0, monthly: book.no_upfront.monthly, months: book.no_upfront.months, then: book.care_plan.monthly };
  const first = Math.round(k.setup * book.deposit_pct) / 100;
  return { plan: 'standard', name: k.name, setup: k.setup, from: !!k.from, first, last: k.setup - first, monthly: k.monthly, months: 0, then: 0 };
}

// ---------------------------------------------------------------------------------------------- the steps
// [id, title, who does it, share of the package's days, one line for the client, how much of the site stands when it is done]
function plan(pkg, pay, rounds) {
  const S = [
    ['details', 'Your details', 'you', 0, 'Name, hours, services and the towns you serve.', 1],
    ['deposit', pay === 'no_upfront' ? 'First monthly payment' : 'Deposit', 'you', 0, 'Work starts when this has arrived.', 1],
    ['photos', 'Logo and photos', 'you', 0.2, 'Your own photos. Phone photos are fine.', 1],
    ['draft', 'First draft', 'us', 0.4, 'You get a private link to open on your phone.', 2],
    ['words', 'Words, photos and contact form in', 'us', 0.6, 'Everything you sent us, in its place.', 3],
    ['changes', 'Your changes', 'you', 0.7, `Tell us what to change. ${rounds} rounds are included.`, 3],
    ['checks', 'Phone, speed and link checks', 'us', 0.85, 'We open every page on a phone and try every button.', 4],
    ['domain', 'Your web address', 'you', 0.85, 'You own it. We help you point it at the new site.', 4],
    ['balance', 'Final payment', 'you', 1, 'Due on launch day, before the site goes live.', 4],
    ['live', 'Live', 'us', 1, 'Your site is open to everyone.', 5],
  ];
  if (pay === 'no_upfront') S.splice(S.findIndex((x) => x[0] === 'balance'), 1);
  if (pkg === 'signature3d') S.splice(4, 0, ['scan', '3D tour or 3D products', 'us', 0.5, 'We build the 3D part from your place or your products.', 2]);
  if (pkg === 'callengine') {
    S.splice(3, 0, ['google', 'Access to your Google profile', 'you', 0.2, 'You add us as a manager. You stay the owner.', 1]);
    S.splice(S.findIndex((x) => x[0] === 'checks'), 0, ['asks', 'Wording of your review request', 'you', 0.7, 'Nothing goes to your customers before you say yes.', 3]);
  }
  return S.map(([id, title, who, f, line, build]) => ({ id, title, who, f, line, build }));
}
const ASK = { deposit: 'the first payment', photos: 'your logo and photos', google: 'let us into your Google profile', asks: 'approve the review request', changes: 'tell us what to change', domain: 'your web address', balance: 'the final payment', details: 'your details' };
export const stepsOf = (p, book) => plan(p.pkg, p.pay, book.revision_rounds || 2);

export function newProject(intake, book, day = today(), id = '') {
  const it = toIntake(intake);
  const pkg = (book.packages || []).some((x) => x.id === it.package) ? it.package : 'starter';
  const p = { v: 1, id: id || 'c' + Math.random().toString(36).slice(2, 10), made: day, sample: !!it.sample, intake: it, pkg, pay: it.pay === 'none' ? 'no_upfront' : 'standard',
    start: '', done: { details: day }, links: { draft: '', site: '' }, files: [], months: {}, domain_renews: '', note: '', msg: '' };
  p.files = startFiles(it, pkg);
  return p;
}
function startFiles(it, pkg) {
  const f = [
    { id: 'logo', name: it.logo_file || 'Logo', kind: 'logo', from: 'you', state: it.logo ? 'in' : 'need' },
    { id: 'photos', name: it.photo_files && it.photo_files.length ? `${it.photo_files.length} photos` : 'Photos of your work, team or shop', kind: 'photo', from: 'you', state: it.photos.length ? 'in' : 'need' },
  ];
  if (it.proof) f.push({ id: 'proof', name: 'Copy of license or award', kind: 'doc', from: 'you', state: 'need' });
  if (pkg === 'callengine') f.push({ id: 'price', name: 'Your price list, if you have one', kind: 'doc', from: 'you', state: 'need' });
  f.push({ id: 'agreement', name: 'Agreement', kind: 'doc', from: 'us', state: 'soon' });
  return f.map((x) => ({ url: '', d: '', ...x }));
}
export const FILE_STATES = { need: 'We need this', soon: 'Coming', in: 'We have it', ready: 'Ready for you', ok: 'Approved' };

/** steps with dates + the one sentence that matters. A step finished late (or late right now) moves the later dates by the same days, and the
 *  page says whose days they were. A step can only be late once everything before it is done. */
export function tracker(p, book, day = today()) {
  const defs = stepsOf(p, book), days = pkgOf(book, p.pkg).days || 7, rows = [];
  let shift = 0, now = null, build = 0; const by = { you: 0, us: 0 };
  for (const s of defs) {
    const d = p.done[s.id] || '', plan0 = isDay(p.start) ? addDays(p.start, Math.round(days * s.f)) : '';
    const due = plan0 ? addDays(plan0, shift) : '';
    const over = due && (d || !now) ? Math.max(0, daysTo(due, d || day)) : 0;
    shift += over; by[s.who] += over;
    const row = { ...s, done: d, due, late: !d && over > 0 };
    if (d) build = Math.max(build, s.build); else if (!now) now = row;
    rows.push(row);
  }
  const n = rows.filter((r) => r.done).length, live = rows.find((r) => r.id === 'live');
  const liveDue = isDay(p.start) ? addDays(p.start, days + shift) : '';
  const waiting = now ? now.who : null;
  let head, line;
  if (live.done) { head = 'Your site is live'; line = `Since ${niceDay(live.done, true)}. ${n === rows.length ? 'Everything on the list is done.' : 'A few small things are still open below.'}`; } else if (!isDay(p.start)) {
    head = 'Ready to start';
    line = now && now.id === 'deposit' ? `The ${days} days start when the ${p.pay === 'no_upfront' ? 'first monthly payment' : 'deposit'} has arrived.` : `${days} days from the start date to launch.`;
  } else {
    const left = daysTo(day, liveDue);
    head = waiting === 'you' ? `Your turn: ${ASK[now.id] || now.title.toLowerCase()}` : `We're on it: ${now.title.toLowerCase()}`;
    line = left > 0 ? `Planned launch ${weekDay(liveDue)}, ${plural(left, 'day', 'days')} from now.` : 'Planned launch is today.';
  }
  if (!isDay(p.start)) build = Math.max(build, p.done.details ? 1 : 0);
  return { rows, now, n, total: rows.length, pct: Math.round((n / rows.length) * 100), head, line, waiting, shift, liveDue, live: live.done || '', build: live.done ? 5 : Math.min(build, 4),
    by,
    shiftLine: !shift || live.done ? '' : [by.us && `We are ${plural(by.us, 'day', 'days')} late, that is on us.`, by.you && `${by.us ? 'Another' : 'The dates moved'} ${plural(by.you, 'day', 'days')} ${by.us ? 'came from waiting' : 'while we waited'} for something from you.`].filter(Boolean).join(' ') };
}
export function setStep(p, id, on, day = today()) {
  if (on) p.done[id] = day; else delete p.done[id];
  if (id === 'deposit') p.start = on ? (p.start || day) : '';
  if (id === 'photos' && on) p.files.forEach((f) => { if ((f.id === 'logo' || f.id === 'photos') && f.state === 'need') { f.state = 'in'; f.d = day; } });
  return p;
}

// ---------------------------------------------------------------------------------------------- the monthly report
export const METRICS = [
  { id: 'calls', label: 'Calls', one: 'call', many: 'calls', hint: 'Taps on the call button. Google profile: Performance, Calls.' },
  { id: 'forms', label: 'Messages', one: 'message', many: 'messages', hint: 'Emails from the website contact form.' },
  { id: 'directions', label: 'Directions', one: 'direction request', many: 'direction requests', hint: 'Google profile: Performance, Directions.' },
  { id: 'visits', label: 'Website visits', one: 'visit', many: 'visits', hint: 'Google profile: Performance, Website clicks, or your visit counter.' },
  { id: 'reviews', label: 'Google reviews', one: 'review', many: 'reviews', hint: 'The total on the Google profile on the last day of the month.', total: true },
];
export function num(v) {   // '' -> null (not entered); '1,204' -> 1204; junk -> null
  if (v === null || v === undefined || v === '') return null;
  const n = Number(String(v).replace(/[,\s]/g, ''));
  return Number.isFinite(n) && n >= 0 && n < 1e8 ? n : null;
}
export function setMonth(p, m, vals) {
  if (!isMonth(m)) return p;
  const r = {};
  for (const k of METRICS) { const n = num(vals[k.id]); if (n !== null) r[k.id] = Math.round(n); }
  const rate = num(vals.rating); if (rate !== null && rate >= 1 && rate <= 5) r.rating = Math.round(rate * 10) / 10;
  for (const k of ['did', 'next']) { const t = lines(vals[k]); if (t.length) r[k] = t; }
  if (Object.keys(r).length) p.months[m] = r; else delete p.months[m];
  return p;
}
const lines = (v) => (Array.isArray(v) ? v : String(v || '').split('\n')).map((x) => cut(x, 200).replace(/^[-*\u2022]\s*/, '')).filter(Boolean).slice(0, 8);
const val = (p, m, k) => { const r = p.months[m]; return r && typeof r[k] === 'number' ? r[k] : null; };
export function contacts(p, m) { const c = val(p, m, 'calls'), f = val(p, m, 'forms'); return c === null && f === null ? null : (c || 0) + (f || 0); }
export const monthsOf = (p) => Object.keys(p.months).filter(isMonth).sort();

export function report(p, book, m) {
  const all = monthsOf(p);
  if (!m || !p.months[m]) m = all[all.length - 1];
  if (!m) return { empty: true, months: [], line: 'Your first report comes at the end of the first full month after launch.' };
  const pm = prevMonth(m), r = p.months[m], hasPrev = !!p.months[pm];
  const rows = METRICS.map((k) => {
    const v = val(p, m, k.id), pv = val(p, pm, k.id), d = v !== null && pv !== null ? v - pv : null;
    return { ...k, v, prev: pv, d, words: v === null ? 'not entered' : d === null ? (k.total ? 'in total' : 'first month we can count') : k.total ? (d === 0 ? 'no new ones' : `${Math.abs(d).toLocaleString('en-US')} ${d > 0 ? 'more' : 'fewer'} than ${niceMonth(pm).split(' ')[0]}`)
      : d === 0 ? `same as ${niceMonth(pm).split(' ')[0]}` : `${Math.abs(d).toLocaleString('en-US')} ${d > 0 ? 'more' : 'fewer'} than ${niceMonth(pm).split(' ')[0]}` };
  });
  const c = contacts(p, m), cp = contacts(p, pm), name = niceMonth(m).split(' ')[0];
  // only compare totals built from the same parts: calls + messages against calls alone would be a false jump
  const same = ['calls', 'forms'].every((k) => (val(p, m, k) === null) === (val(p, pm, k) === null));
  const what = (n) => (val(p, m, 'calls') === null ? (n === 1 ? 'message' : 'messages') : val(p, m, 'forms') === null ? (n === 1 ? 'call' : 'calls') : n === 1 ? 'call or message' : 'calls and messages');
  let head = `Your ${name} report`, line = 'Nobody has entered calls or messages for this month yet.';
  if (c !== null) {
    head = c === 0 ? `No ${what(2).replace(' and ', ' or ')} in ${name}` : `${c.toLocaleString('en-US')} ${what(c)} in ${name}`;
    const d = cp !== null && same ? c - cp : null;
    line = d === null ? (cp !== null ? `${niceMonth(pm).split(' ')[0]} was counted another way, so the two are not compared.` : 'There is no earlier month to compare with yet.') : d === 0 ? `The same as in ${niceMonth(pm).split(' ')[0]}.` : `${Math.abs(d).toLocaleString('en-US')} ${d > 0 ? 'more' : 'fewer'} than in ${niceMonth(pm).split(' ')[0]}.`;
    if (d !== null && d !== 0 && Math.max(c, cp) < 20) line += ' These are small numbers, so one busy week changes them a lot.';
  }
  const series = {};
  const span = Array.from({ length: Math.min(12, Math.max(6, all.length ? monthSpan(all[0], m) + 1 : 6)) }, (_, i, a) => prevMonth(m, Math.min(12, Math.max(6, monthSpan(all[0], m) + 1)) - 1 - i));
  for (const k of METRICS) series[k.id] = span.map((x) => ({ m: x, v: val(p, x, k.id) }));
  const pay = money(p, book).monthly;
  return { empty: false, m, months: all, title: niceMonth(m), head, line, rows, rating: typeof r.rating === 'number' ? r.rating : null, did: r.did || [], next: r.next || [], contacts: c, hasPrev, series,
    soFar: soFar(p), cost: c ? { per: Math.round((pay / c) * 100) / 100, monthly: pay, line: `${usd(pay)} plan divided by ${plural(c, 'contact', 'contacts')}` } : null };
}
const monthSpan = (a, b) => (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + (+b.slice(5) - +a.slice(5));

/** everything entered since launch, for the report's last line and the renewal note; null until two months are in */
export function soFar(p) {
  const ms = monthsOf(p).filter((m) => contacts(p, m) !== null); if (ms.length < 2) return null;
  const n = ms.reduce((a, m) => a + contacts(p, m), 0), rv = monthsOf(p).map((m) => val(p, m, 'reviews')).filter((x) => x !== null), up = rv.length > 1 ? rv[rv.length - 1] - rv[0] : 0;
  return { n, months: ms.length, reviews: up, line: `${plural(n, 'call or message', 'calls and messages')} in the ${ms.length} months counted so far${up > 0 ? `, and ${plural(up, 'new Google review', 'new Google reviews')}` : ''}.` };
}

/** a pasted table (a header with month, calls, ... then one line per month) -> how many months went in */
export function pasteMonths(p, text) {
  const L = String(text || '').trim().split(/\r?\n/).map((x) => x.split(/\t|;|,(?!\d{3}(?:\D|$))/).map((y) => y.trim().replace(/^"|"$/g, '')));
  if (L.length < 2) return 0;
  const names = { month: 'month', calls: 'calls', messages: 'forms', forms: 'forms', directions: 'directions', visits: 'visits', 'website visits': 'visits', reviews: 'reviews', 'google reviews': 'reviews', rating: 'rating' };
  const h = L[0].map((x) => names[x.toLowerCase()] || ''), im = h.indexOf('month');
  if (im < 0) return 0;
  let n = 0;
  for (const row of L.slice(1)) {
    const m = (row[im] || '').slice(0, 7); if (!isMonth(m)) continue;
    const cur = p.months[m] || {}, v = { ...cur };
    h.forEach((k, i) => { if (k && k !== 'month' && num(row[i]) !== null) v[k] = row[i]; });
    setMonth(p, m, v); if (p.months[m]) n++;
  }
  return n;
}

// ---------------------------------------------------------------------------------------------- plan and renewals
export function renewals(p, book, day = today()) {
  const out = [], live = p.done.live, M = money(p, book), cp = book.care_plan, k = pkgOf(book, p.pkg);
  const add = (id, date, title, line, amount = 0) => { const n = daysTo(day, date); out.push({ id, date, title, line, amount, days: n, state: n < 0 ? 'past' : n <= 30 ? 'soon' : 'later' }); };
  if (isDay(live)) {
    if (M.plan === 'no_upfront') {
      add('switch', addMonths(isDay(p.start) ? p.start : live, M.months), `${usd(M.monthly)} plan is paid off`, `After ${M.months} payments it becomes the care plan at ${usd(M.then)} a month.`, M.then);
    } else if (p.pkg === 'callengine') {
      add('min', addMonths(live, k.min_months || 3), `First ${k.min_months || 3} months are up`, `From here the ${usd(M.monthly)} plan goes on month by month.`, M.monthly);
    } else {
      const end = addMonths(live, cp.term_months);
      add('notice', addDays(end, -cp.notice_days), 'Last day to say you want to stop', `The care plan needs ${cp.notice_days} days' notice.`);
      add('term', end, 'First year of the care plan ends', `From here it goes on month by month at ${usd(cp.monthly)}.`, cp.monthly);
    }
    let q = 1; while (daysTo(day, addMonths(live, q * 3)) < 0 && q < 80) q++;
    add('fresh', addMonths(live, q * 3), 'Fresh photos and a speed check', 'Every three months: send us new photos or news, we test the site again.');
  }
  if (isDay(p.domain_renews)) add('domain', p.domain_renews, `${p.intake.domain || 'Your web address'} renews`, 'You own it, so your registrar bills you. Check that the card on file still works.');
  return out.sort((a, b) => a.date.localeCompare(b.date));
}
export function planWords(p, book) {
  const M = money(p, book), cp = book.care_plan;
  const pay = M.plan === 'no_upfront' ? `${usd(M.monthly)} a month for ${M.months} months, nothing upfront. Then ${usd(M.then)} a month.`
    : `${M.from ? 'From ' : ''}${usd(M.setup)} once, ${usd(M.first)} to start and ${usd(M.last)} on launch day. Then ${usd(M.monthly)} a month.`;
  const inc = p.pkg === 'callengine' ? ['Google profile kept fresh: posts, photos, hours', 'Review requests after a job, in words you approved', 'Reviews answered', 'This report every month']
    : ['Hosting and updates', `Small changes, up to ${cp.edit_minutes} minutes a month`, 'A monthly check on a real phone', 'Your hours kept the same here and on Google'];
  return { name: M.name, pay, includes: inc, own: 'Your words, photos, logo and web address belong to you, always.' };
}
const icsText = (s) => String(s).replace(/[\\;,]/g, (c) => '\\' + c).replace(/\r?\n/g, '\\n');
export function ics(p, book, day = today()) {
  const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//client dates//EN'];
  for (const r of renewals(p, book, day)) {
    if (r.days < 0) continue;
    L.push('BEGIN:VEVENT', `UID:${p.id}-${r.id}-${r.date}@client-dates`, `DTSTAMP:${day.replace(/-/g, '')}T120000Z`, `DTSTART;VALUE=DATE:${r.date.replace(/-/g, '')}`,
      `SUMMARY:${icsText(`${p.intake.name}: ${r.title}`)}`, `DESCRIPTION:${icsText(r.line)}`, 'BEGIN:VALARM', 'TRIGGER:-P7D', 'ACTION:DISPLAY', `DESCRIPTION:${icsText(r.title)}`, 'END:VALARM', 'END:VEVENT');
  }
  return L.concat('END:VCALENDAR', '').join('\r\n');
}

// ---------------------------------------------------------------------------------------------- the private link
// Everything sits behind the # of the link: a browser never sends that part to any server. Left out: the owner's note, email, street, licence notes.
export function forClient(p, day = today()) {
  const i = p.intake;
  return clean({ v: 1, id: p.id, asof: day, sample: p.sample, pkg: p.pkg, pay: p.pay, start: p.start, done: p.done, links: p.links, files: p.files, months: p.months, domain_renews: p.domain_renews, msg: p.msg,
    intake: { name: i.name, trade: i.trade, phone: i.phone, town: i.town, state: i.state, domain: i.domain, hours: i.hours, tagline: i.tagline, services: i.services.map((x) => [x[0], '']), package: i.package, style: i.style } });
}
/** a project from a link or a file, with every field checked: wrong types and unknown fields fall away */
export function clean(q) {
  if (!q || typeof q !== 'object' || !q.intake || typeof q.intake !== 'object') return null;
  const it = toIntake(q.intake); if (!it.name) return null;
  const o = { v: 1, id: cut(q.id, 24).replace(/[^A-Za-z0-9_-]/g, '') || 'c0', made: isDay(q.made) ? q.made : '', asof: isDay(q.asof) ? q.asof : '', sample: !!(q.sample || it.sample), intake: it,
    pkg: ['starter', 'callengine', 'signature3d'].includes(q.pkg) ? q.pkg : 'starter', pay: q.pay === 'no_upfront' ? 'no_upfront' : 'standard', start: isDay(q.start) ? q.start : '', done: {},
    links: { draft: safeUrl(q.links && q.links.draft), site: safeUrl(q.links && q.links.site) }, files: [], months: {}, domain_renews: isDay(q.domain_renews) ? q.domain_renews : '', note: cut(q.note, 2000), msg: cut(q.msg, 600) };
  for (const [k, d] of Object.entries(q.done || {})) if (/^[a-z]{2,12}$/.test(k) && isDay(d)) o.done[k] = d;
  for (const f of (Array.isArray(q.files) ? q.files : []).slice(0, 60)) {
    if (!f || typeof f !== 'object' || !cut(f.name, 120)) continue;
    o.files.push({ id: cut(f.id, 24).replace(/[^A-Za-z0-9_-]/g, '') || 'f' + o.files.length, name: cut(f.name, 120), kind: ['logo', 'photo', 'doc', 'link', 'video'].includes(f.kind) ? f.kind : 'doc', from: f.from === 'us' ? 'us' : 'you',
      state: FILE_STATES[f.state] ? f.state : 'need', url: safeUrl(f.url), d: isDay(f.d) ? f.d : '' });
  }
  for (const [m, r] of Object.entries(q.months || {}).slice(0, 120)) if (r && typeof r === 'object') setMonth(o, m, r);
  return o;
}
const b64 = (u8) => { let s = ''; for (let i = 0; i < u8.length; i += 8192) s += String.fromCharCode(...u8.subarray(i, i + 8192)); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); };
const unb64 = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const MAXOUT = 400000;
export async function encode(obj) {
  const raw = new TextEncoder().encode(JSON.stringify(obj));
  if (typeof CompressionStream === 'undefined') return 'j' + b64(raw);
  try { return 'z' + b64(new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer())); } catch { return 'j' + b64(raw); }
}
/** the form with what we already know filled in: intake/#f=... (their own details only; the owner's note is not part of an intake) */
export const encodeIntake = (it) => encode(toIntake(it));
export async function decodeIntake(s) { const j = await unpack(s); return j && typeof j === 'object' && !Array.isArray(j) ? toIntake(j) : null; }
export async function decode(s) { return clean(await unpack(s)); }
async function unpack(s) {
  s = String(s || ''); if (s.length < 10 || s.length > 200000 || !/^[zj][A-Za-z0-9_-]+$/.test(s)) return null;
  try {
    let u8 = unb64(s.slice(1));
    if (s[0] === 'z') {
      const rd = new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(), parts = []; let n = 0;
      for (;;) { const { done, value } = await rd.read(); if (done) break; n += value.length; if (n > MAXOUT) { rd.cancel(); return null; } parts.push(value); }
      u8 = new Uint8Array(n); let k = 0; for (const x of parts) { u8.set(x, k); k += x.length; }
    }
    return JSON.parse(new TextDecoder().decode(u8));
  } catch { return null; }
}

// ---------------------------------------------------------------------------------------------- the owner's desk
const theirs = (t) => { t = t.toLowerCase().replace(/\byour\b/g, 'their'); return /^(the|their|access)\b/.test(t) ? t : 'the ' + t; };
/** the next thing to do for one client, most urgent first: {rank, title, why, draft} */
export function nextMove(p, book, day = today()) {
  const t = tracker(p, book, day), mlast = prevMonth(day.slice(0, 7));
  if (t.live) {
    const owed = t.rows.find((r) => (r.id === 'deposit' || r.id === 'balance') && !r.done);   // live and not paid: that comes before a report
    if (owed) return { rank: 1, title: `Collect the ${owed.title.toLowerCase()}`, why: 'The site is live and this is not ticked yet.', tab: 'steps', draft: '' };
    if (!p.months[mlast] && t.live.slice(0, 7) <= mlast) return { rank: 2, title: `Enter the ${niceMonth(mlast).split(' ')[0]} numbers`, why: 'The monthly report is due.', tab: 'months', draft: '' };
    const r = renewals(p, book, day).find((x) => x.state === 'soon');
    if (r) return { rank: 3, title: r.title, why: r.days === 0 ? 'Today.' : `In ${plural(r.days, 'day', 'days')}.`, tab: 'plan', draft: 'renew' };
    return { rank: 9, title: 'Nothing due', why: 'Live and up to date.', tab: 'steps', draft: '' };
  }
  const n = t.now;
  if (n.who === 'us') return { rank: n.late ? 0 : 1, title: n.title, why: n.late ? `Was due ${niceDay(n.due)}.` : n.due ? `Due ${niceDay(n.due)}.` : 'Your side.', tab: 'steps', draft: '' };
  return { rank: n.late ? 1 : 4, title: `Waiting for ${theirs(n.title)}`, why: n.late ? `${plural(daysTo(n.due, day), 'day', 'days')} late. Send a reminder.` : 'On their side.', tab: 'steps', draft: n.id === 'deposit' ? 'deposit' : 'remind' };
}
export function totals(list, book, day = today()) {
  const real = list.filter((p) => !p.sample); let monthly = 0, open = 0;
  for (const p of real) {
    const M = money(p, book);
    if (p.done.live || (M.plan === 'no_upfront' && p.done.deposit)) monthly += M.plan === 'no_upfront' && isDay(p.start) && daysTo(addMonths(p.start, M.months), day) >= 0 ? M.then : M.monthly;
    if (M.plan === 'standard') { if (!p.done.deposit) open += M.first; if (!p.done.balance) open += M.last; }
  }
  return { clients: real.length, building: real.filter((p) => !p.done.live).length, live: real.filter((p) => p.done.live).length, monthly, open };
}
/** messages to copy; he sends them himself. link = the private link, me = the agency's name (may be empty) */
export function draft(kind, p, book, link, me = '', day = today()) {
  const t = tracker(p, book, day), M = money(p, book), sign = me ? `\n\n${me}` : '', hi = `Hi${p.intake.contact ? ' ' + p.intake.contact.split(' ')[0] : ''},\n\n`, at1 = link ? `\n\n${link}` : '';
  const need = p.files.filter((f) => f.from === 'you' && f.state === 'need').map((f) => f.name.toLowerCase());
  const D = {
    welcome: ['Your project page', `${hi}here is the private page for your new website. It shows where we are, what we need from you and the planned launch day.${at1}\n\nPlease keep the link to yourself: anyone who has it can open the page.${sign}`],
    deposit: ['To get started', `${hi}we are ready to start on the website for ${p.intake.name}. The first payment is ${usd(M.first)}. The ${pkgOf(book, p.pkg).days} days to launch begin when it has arrived.${at1}${sign}`],
    remind: ['One thing we need', `${hi}we can go on with your website as soon as we have this from you: ${t.now ? t.now.title.toLowerCase() : 'your answer'}.${t.now && t.now.id === 'photos' && need.length ? ` Still open: ${need.join(', ')}.` : ''} Every day it waits moves the launch by a day.${at1}${sign}`],
    draft: ['Your first draft', `${hi}the first draft of your website is ready. Open it on your phone and tell us what you would change. ${book.revision_rounds} rounds of changes are included.${p.links.draft ? `\n\n${p.links.draft}` : ''}${at1}${sign}`],
    live: ['Your site is live', `${hi}your new website is live${p.intake.domain ? `: https://${p.intake.domain}` : ''}.\n\nPlease open it once on your own phone and tap the call button.${at1}${sign}`],
    report: ['Your monthly report', (() => { const r = report(p, book); return `${hi}${r.empty ? r.line : `${r.head}. ${r.line}`}${at1}${sign}`; })()],
    renew: ['A date coming up', (() => { const r = renewals(p, book, day).find((x) => x.days >= 0); return `${hi}${r ? `${niceDay(r.date, true)}: ${r.title.charAt(0).toLowerCase() + r.title.slice(1)}. ${r.line}` : 'no dates are coming up.'}${soFar(p) ? `\n\nWhat your site brought in: ${soFar(p).line}` : ''}\n\nIf you want to change anything, just answer this message.${at1}${sign}`; })()],
  };
  const d = D[kind] || D.welcome; return { subject: `${d[0]}: ${p.intake.name}`, body: d[1] };
}
