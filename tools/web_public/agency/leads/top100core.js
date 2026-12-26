// TOP 100 core (pure, node-tested: tests/test_w26_a_leads.mjs). No DOM, no network. The phone's own do-not-contact lists are read here and always win.
import { nextWindow, whenWords, normPhone, addDays, partsIn } from '../callcore.js';

export const MARK_KEY = 'agency.leads.status.v1';       // shared with leads/ and outreach/: {id: {s, t}}
export const CALLS_KEY = 'agency.calls.v1', CRM_KEY = 'agency.crm.v1', PORTAL_KEY = 'agency.portal.v1', BOT_KEY = 'agency.bot.v1', TOUCH_KEY = 'agency.outreach.v1';
export const JOB_KEY = 'agency.leads.jobvalue.v1';      // {trade: $} typed by the owner, this phone only
const TZ = 'America/New_York';
const NEVER = new Set(['dnc', 'no', 'notinterested']);  // "Not interested: never contact again" (outreachcore.js)
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const parse = (t) => { try { return JSON.parse(t || 'null'); } catch (_) { return null; } };
export const nameKey = (s) => String(s || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, '');

/** every "do not contact" this phone knows, from all the agency apps -> {ids, phones, names, n, broken}. get(key) = localStorage.getItem.
 *  broken = a list that is saved but cannot be read: then nobody may be contacted until it is fixed (never "no list, so go"). */
export function doNotContact(get) {
  const ids = new Set(), phones = new Set(), names = new Set(), broken = [];
  const read = (k) => { let t = null; try { t = get(k); } catch (_) { broken.push(k); return null; } if (!t) return null; const j = parse(t); if (j === null) broken.push(k); return j; };
  const add = (id, phone, name) => { if (id) ids.add(String(id)); const p = normPhone(phone); if (p) phones.add(p); if (name) names.add(nameKey(name)); };
  const marks = read(MARK_KEY);
  if (isObj(marks)) for (const [id, v] of Object.entries(marks)) if (isObj(v) && NEVER.has(v.s)) add(id, v.p, v.n);
  const calls = read(CALLS_KEY);
  if (isObj(calls)) {
    for (const p of Array.isArray(calls.optouts) ? calls.optouts : []) add('', p);
    for (const L of Array.isArray(calls.leads) ? calls.leads : []) if (isObj(L) && (L.optout || L.emailOptOut || L.stage === 'dnc' || L.stage === 'notinterested' || L.dnc === 'listed')) add(L.id, L.phone, L.name);
  }
  const crm = read(CRM_KEY);
  if (isObj(crm) && isObj(crm.leads)) for (const [id, v] of Object.entries(crm.leads)) if (isObj(v) && v.stage === 'dnc') add(id, v.phone, v.name);
  const po = read(PORTAL_KEY);
  if (isObj(po)) {
    for (const id of Array.isArray(po.dnc) ? po.dnc : []) add(id, isObj(po.phones) ? po.phones[id] : '');
    for (const e of Array.isArray(po.log) ? po.log : []) if (isObj(e) && NEVER.has(e.k)) add(e.id, isObj(po.phones) ? po.phones[e.id] : '');
    if (isObj(po.dncCheck)) for (const [id, v] of Object.entries(po.dncCheck)) if (v === 'listed') add(id);
  }
  const bot = read(BOT_KEY);
  const walk = (x, id) => { if (isObj(x)) { const w = x.stage || x.decision || x.to || x.d || x.s; if (id && w === 'dnc') add(id); for (const [k, v] of Object.entries(x)) { if (v === 'dnc' && !['stage', 'decision', 'to', 'd', 's'].includes(k)) add(k); else if (isObj(v)) walk(v, k); } } };
  walk(bot, '');
  return { ids, phones, names, n: Math.max(ids.size, phones.size), broken };
}
export function blocked(row, contact, dnc) {
  if (dnc.ids.has(row.id)) return true;
  const p = normPhone(contact && contact.phone);
  return !!(p && dnc.phones.has(p)) || dnc.names.has(nameKey(row.name));
}

/** the text to save when he taps "Do not contact": the shared marks + the call app's opt-out phones, nothing else touched -> {key: text} */
export function dncWrites(get, row, contact, nowMs) {
  const out = {}, marks = parse(get(MARK_KEY)) || {};
  marks[row.id] = { s: 'dnc', t: nowMs, n: row.name, ...(normPhone(contact && contact.phone) ? { p: normPhone(contact.phone) } : {}) };
  out[MARK_KEY] = JSON.stringify(marks);
  const p = normPhone(contact && contact.phone), t = get(CALLS_KEY), calls = t ? parse(t) : { v: 1, app: 'agency-calls', leads: [], log: [], optouts: [] };
  if (p && isObj(calls)) {
    calls.optouts = Array.isArray(calls.optouts) ? calls.optouts : [];
    if (!calls.optouts.map(normPhone).includes(p)) calls.optouts.push(p);
    for (const L of Array.isArray(calls.leads) ? calls.leads : []) if (isObj(L) && normPhone(L.phone) === p) { L.optout = true; L.emailOptOut = true; L.stage = 'dnc'; }
    out[CALLS_KEY] = JSON.stringify(calls);
  }
  return out;
}

// ---- the data
const KINDS = { dead: 'Site is gone', cert: 'Security warning', weak: 'Dated site', none: 'No website found' };
export const kindWord = (k) => KINDS[k] || 'Prospect';
export function cleanDoc(j) {
  if (!isObj(j) || j.kind !== 'leads-top100' || !Array.isArray(j.leads)) return null;
  const s = (v, n) => (typeof v === 'string' ? v.slice(0, n) : '');
  const leads = j.leads.filter((r) => isObj(r) && r.id && r.name && isObj(r.p) && Array.isArray(r.facts)).map((r) => ({ rank: +r.rank || 0, id: s(r.id, 60), name: s(r.name, 100), town: s(r.town, 40), trade: s(r.trade, 40),
    kind: KINDS[r.kind] ? r.kind : 'none', url: /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(r.url || '') ? r.url : '', codes: (r.codes || []).filter((c) => typeof c === 'string'), score: +r.score || 0,
    p: { need: +r.p.need || 0, worth: +r.p.worth || 0, reach: +r.p.reach || 0, sure: +r.p.sure || 0 },
    facts: r.facts.filter((f) => isObj(f) && f.t && f.d).map((f) => ({ t: s(f.t, 240), d: s(f.d, 10), s: s(f.s, 120) })), has: isObj(r.has) ? r.has : {},
    pkg: isObj(r.pkg) ? { name: s(r.pkg.name, 40), setup: +r.pkg.setup || 0, monthly: +r.pkg.monthly || 0 } : null }));
  return { ...j, leads };
}
export const townFile = (town) => 'towns/' + String(town || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') + '.json';
export const ageDays = (iso, nowMs) => { const t = Date.parse(iso + 'T12:00:00Z'); return Number.isFinite(t) ? Math.max(0, Math.floor((nowMs - t) / 864e5 + 0.5)) : null; };
export function dayWords(iso) { const d = new Date(iso + 'T12:00:00Z'); return Number.isFinite(+d) ? d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }) : ''; }

const TRADE_KEY = { roofing: 'contractor', HVAC: 'contractor', plumbing: 'contractor', electrical: 'contractor', solar: 'contractor', 'remodeling / trades': 'contractor', landscaping: 'contractor', 'home services': 'contractor',
  auto: 'auto', dental: 'medical', 'health (medical-adjacent)': 'medical', health: 'medical', professional: 'professional', fitness: 'fitness', beauty: 'salon', retail: 'retail', 'restaurant / food': 'restaurant' };
export const tradeKey = (t) => TRADE_KEY[t] || 'other';

/** the next good calling time for this trade in Maryland (the call app's own rules: legal hours, holidays, no Sundays), or null */
export function callTime(row, rules, nowMs) {
  const w = rules ? nextWindow({ name: row.name, state: 'MD', city: row.town, trade: tradeKey(row.trade) }, nowMs, rules, { defaultState: 'MD' }) : null;
  return w ? { start: w.start, now: w.start <= nowMs, words: whenWords(w.start, TZ, nowMs) } : null;
}
export const today = (nowMs) => partsIn(nowMs, TZ).date;
const TRADE_WORD = { 'remodeling / trades': 'Contractor', HVAC: 'Heating and cooling', roofing: 'Roofing', plumbing: 'Plumbing', electrical: 'Electrical', solar: 'Solar', landscaping: 'Landscaping', 'home services': 'Home services', auto: 'Auto shop',
  dental: 'Dental office', 'health (medical-adjacent)': 'Health practice', health: 'Health practice', professional: 'Office', fitness: 'Gym or studio', beauty: 'Salon' };
export const tradeWord = (t) => TRADE_WORD[t] || 'Local business';
/** the one line under a name, made only from the row's dated facts */
export function headline(row) {
  if (row.kind !== 'none') return row.facts[0].t;
  const two = row.facts.some((f) => /newest monthly map/.test(f.t) && /no website/i.test(f.t)), n = (row.facts.map((f) => /tried the (\d+)/.exec(f.t)).find(Boolean) || [])[1];
  return 'No website found' + (two || n ? ': ' + [two ? 'not on two maps' : 'not on the map', n ? `not at ${n} likely address${n === '1' ? '' : 'es'}` : ''].filter(Boolean).join(', ') : '');
}
/** outreach touches [{k, d}] or the mark's date -> the last contact day */
function lastTouch(mark, touches) {
  const T = (Array.isArray(touches) ? touches : []).filter((t) => t && /^\d{4}-\d\d-\d\d$/.test(t.d)).map((t) => t.d).sort();
  if (!T.length && mark && mark.t) T.push(today(mark.t));
  return T;
}
/** ONE next move for one lead. {go: check | call | email | walk | follow | wait | close | deliver | stop, label, why, when, sort} */
export function nextMove(row, ctx) {
  const { mark, touches, contact, dnc, rules, nowMs } = ctx, s = (mark && mark.s) || '', day = today(nowMs);
  if (dnc && dnc.broken.length) return { go: 'stop', label: 'Stop: a do-not-contact list on this phone cannot be read', why: 'Contact nobody until it opens again.', when: '', sort: 9 };
  if (NEVER.has(s) || (dnc && blocked(row, contact, dnc))) return { go: 'stop', label: 'Do not contact', why: 'They are on your do-not-contact list. This always wins.', when: '', sort: 9 };
  if (contact === null && dnc && dnc.phones.size) return { go: 'stop', label: 'Wait: their number could not load', why: 'So it cannot be checked against your do-not-contact list. Try again with a signal.', when: '', sort: 7 };
  if (s === 'won') return { go: 'deliver', label: 'Start the job', why: 'They said yes.', when: '', sort: 8 };
  if (s === 'lost') return { go: 'stop', label: 'Closed', why: 'Marked as lost.', when: '', sort: 9 };
  const ct = callTime(row, rules, nowMs), callWhen = ct ? (ct.now ? 'now is a good time' : ct.words) : '';
  if (s === 'replied' || s === 'interested') return { go: 'close', label: 'Answer them today', why: 'They wrote back or said yes to a look. This is worth more than any new lead.', when: callWhen, sort: 0 };
  if (s === 'booked') return { go: 'close', label: 'Get ready for the call', why: 'A call is booked. Read this page just before it.', when: '', sort: 0 };
  const T = lastTouch(mark, touches);
  if (s && s !== 'demo') {
    const n = Math.max(1, T.length), d0 = T[0] || day, due = addDays(d0, n === 1 ? 3 : 7);
    if (n >= 3) return { go: 'stop', label: 'Leave them be', why: 'Three tries, no answer.', when: '', sort: 7 };
    if (due > day) return { go: 'wait', label: n === 1 ? 'Wait, then one follow-up' : 'Wait, then the last note', why: `First contact was ${dayWords(d0)}.`, when: dayWords(due), sort: 6 };
    return { go: 'follow', label: n === 1 ? 'Send the short follow-up' : 'Send the last note', why: `First contact was ${dayWords(d0)}, no answer yet.`, when: 'today', sort: 1 };
  }
  const has = row.has || {}, callShort = callWhen ? (ct.now ? 'Call now' : 'Call ' + callWhen) : 'Call';
  if (row.kind === 'dead' || row.kind === 'cert') return { go: 'call', short: callShort, label: row.kind === 'dead' ? 'Check it is still down, then call' : 'Open their site, then call', why: 'You have one clear fact to tell them, and it is easy to check together on the phone.', when: callWhen, sort: 2 };
  if (row.kind === 'weak') return has.email ? { go: 'email', short: 'Email any day', label: 'Open their site, then email the 3 facts', why: 'They list a public business email, and the facts are easier to read than to hear.', when: 'any day', sort: 3 }
    : { go: 'call', short: callShort, label: 'Open their site, then call', why: 'No public email, so the phone is the way in.', when: callWhen, sort: 3 };
  if (has.phone) return { go: 'call', short: callShort, label: 'Search their name, then call', why: 'The maps can miss a website. Ten seconds on Google saves a wrong first line.', when: callWhen, sort: 4 };
  return { go: 'walk', label: 'Search their name, then stop by', why: 'No phone on the map.', when: 'business hours', sort: 5 };
}

// ---- the audit page (words)
const MEANS = {
  dead: 'Someone who taps their web address sees an error page. The map listing and old cards still point there.',
  cert: 'Browsers stop visitors with a full-page warning before the site opens. Renewing the certificate fixes it.',
  phone: 'Visitors on a phone have to pinch and zoom to read it.', secure: 'Browsers print "Not secure" next to their name.', year: 'It can look like nobody updates the site, even when the business is busy.',
  code: 'Old parts can break in new browsers, and changes take longer.', title: 'The search result has no proper headline.', desc: 'Google picks a random line from the page for the search result.',
  tap: 'A visitor has to copy the number by hand to call.', slow: 'Some visitors leave before the page shows.', schema: 'Hours, phone and address are harder for search engines and assistants to read.',
  free: 'The address shows the website builder\'s name next to theirs.', none: 'People who search for them find a map pin, and no page of their own with services, photos or prices.' };
export const meaning = (code) => MEANS[code] || '';
export function opener(row) {
  const u = row.url;
  if (row.kind === 'dead') return `Hi, is this the owner of ${row.name}? I build websites for local businesses. I typed in ${u} and it did not open for me. Did you know it is down? I can make you a free sample page to look at, no strings. Where can I send it?`;
  if (row.kind === 'cert') return `Hi, is this the owner of ${row.name}? I build websites for local businesses. When I open ${u}, my browser shows a security warning before your page. It is a small fix, and I can tell you what it is. Would that help?`;
  if (row.kind === 'weak') return `Hi, is this the owner of ${row.name}? I build websites for local businesses. I opened ${u} on my phone and wrote down a few things a customer would trip over. Can I send you the one-page list? It is free.`;
  return `Hi, is this the owner of ${row.name}? I build websites for local businesses. I looked for your website and could only find the map listing. Do you have one I missed? If not, I can make you a free sample page to look at. Where can I send it?`;
}
/** the first email (he reads it, signs it and sends it himself; the law wants his name and postal address in it) */
export function emailText(row) {
  const top = row.kind === 'none' ? ['I looked for your website and could only find the map listing.'] : row.facts.slice(0, Math.min(3, row.codes.length)).map((f) => f.t + '.');
  return `Hi,\n\nI build websites for local businesses in Maryland. I had a look at ${row.url || row.name} on ${dayWords(row.facts[0].d)}:\n\n${top.map((t) => '- ' + t).join('\n')}\n\nI can make you a free sample page so you can see the difference. Would you like one?\n\n[your name]\n[your business name and postal address]\nThis is a sales email. Reply "no" and I will not write again.`;
}
/** how many extra jobs pay for the first year (his own number for one job; nothing is assumed) */
export function breakEven(pkg, job) {
  const j = Number(job); if (!pkg || !(j > 0)) return null;
  const year = pkg.setup + 12 * pkg.monthly; return { year, jobs: Math.ceil(year / j) };
}
export function filter(rows, o) { return rows.filter((r) => (!o.kind || r.kind === o.kind || (o.kind === 'dead' && r.kind === 'cert')) && (!o.trade || r.trade === o.trade) && (!o.town || r.town === o.town)); }
