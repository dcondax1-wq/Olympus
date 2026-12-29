// THE CHANGE REQUEST (dress rehearsal, 2026-12-27): what a client writes in plain words -> changes to their file. Pure, no page, no network.
//   read(text, intake, {today, page}) -> {done: [{what, from, to, at, note}], left: [sentences it did not understand], need: [photo jobs], next: the changed file}
// It never guesses in silence: every change says what it was and what it becomes, a reading that could be wrong carries a note, and what it does
// not understand is handed back word for word. The file given in is never touched. tests/test_agency_golive.py
import { parseHours, hoursString, hoursNice, clock, cleanPhone, phoneDigits, emailOk, needsProof, toIntake, DAYS } from '../intake/intakecore.js?v=2';

const DAY = { mon: 0, tue: 1, wed: 2, thu: 3, fri: 4, sat: 5, sun: 6 }, D = '(mon|tue|wed|thu|fri|sat|sun)[a-z]*\\.?';
const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'], M = '(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.?';
const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 };
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1), trim = (s) => String(s || '').trim().replace(/^["'\u201c\u2018]+|["'\u201d\u2019]+$/g, '').replace(/[.,;:!]+$/, '').replace(/^(?:the|a|an|our|my)\s+/i, '').trim();
const quoted = (s) => String(s || '').trim().replace(/^["\u201c]|["\u201d]\.?$/g, '').trim(), low = (s) => String(s || '').toLowerCase();
const VERBS = '(?:please\\s+)?(?:change|swap|replace|add|remove|delete|drop|take|set|put|make|update|use|we|our|my|the|also|and|i|can you|could you|new|closed|open|no longer|stop)\\b';

/** one message -> single requests. Dots in times, emails and web addresses do not split; quoted text stays whole. */
export function split(text) {
  const keep = [], t = String(text || '').replace(/\r/g, '').replace(/^((?:please )?(?:(?:change|set|make) )?(?:the |our )?(?:about|headline|notice|banner|for [^:\n]{2,40} say)\b[^:\n"]{0,40}:)\s*([^"\n]+)$/gim, '$1 "$2"').replace(/["\u201c]([^"\u201d]{1,900})["\u201d]/g, (m) => { keep.push(m); return `\u0001${keep.length - 1}\u0001`; })
    .replace(/\b([ap])\.\s?m\.?/gi, '$1m').replace(/^\s*(?:[-*\u2022]|\d+[.)])\s+/gm, '\n');
  return t.split(new RegExp(`\\n+|;\\s+|(?<=[.!?])\\s+(?=[A-Z\\u0001])|,?\\s+(?:and|also|then|plus)\\s+(?=(?:please\\s+)?(?:change|swap|replace|add|remove|delete|drop|take off|update|set|put|make|our (?:phone|number|email|address|hours)|the (?:phone|number|email|address|hours)|we (?:also|no longer|moved|are closed))\\b)`, 'i'))
    .map((s) => s.replace(/\u0001(\d+)\u0001/g, (_, i) => keep[+i]).trim()).filter((s) => s.replace(/[^a-z0-9]/gi, '').length > 1 && !/^(hi|hello|hey|thanks|thank you|best|regards|cheers|good (morning|afternoon|evening))\b[^:]{0,30}$/i.test(s));
}

// ------------------------------------------------------------------------------------------------ hours
function daysIn(s) {
  const out = new Set(); let t = low(s);
  if (/\b(every ?day|daily|all week|seven days|7 days)\b/.test(t)) for (let i = 0; i < 7; i++) out.add(i);
  if (/\bweek ?days?\b/.test(t)) for (let i = 0; i < 5; i++) out.add(i); if (/\bweek ?ends?\b/.test(t)) { out.add(5); out.add(6); }
  t = t.replace(new RegExp(`\\b${D}\\s*(?:-|\u2013|to|through|thru|till?|until)\\s*${D}(?![a-z])`, 'g'), (_, a, b) => { for (let i = DAY[a]; ; i = (i + 1) % 7) { out.add(i); if (i === DAY[b]) break; } return ' '; });
  for (const m of t.matchAll(new RegExp(`\\b${D}(?![a-z])`, 'g'))) if (/^(mon|tues?|wed(nes)?|thu(rs?)?|fri|sat(ur)?|sun)(days?)?\.?$/.test(m[0])) out.add(DAY[m[1]]);
  return [...out].sort();
}
const TIME = '(\\d{1,2})(?::(\\d\\d))?\\s*([ap])?m?\\b|\\b(noon|midnight)\\b';
function toMin(m, side) {   // side: 'a' opening, 'p' closing, used only when nobody said am or pm
  if (m[4]) return { v: m[4] === 'noon' ? 720 : 1440, sure: true }; let h = +m[1]; const mi = +(m[2] || 0); if (h > 24 || mi > 59) return null;
  if (h > 12) return { v: h * 60 + mi, sure: true }; if (!h) return null; if (m[3]) return { v: ((h % 12) + (m[3] === 'p' ? 12 : 0)) * 60 + mi, sure: true };
  return { v: ((h % 12) + (side === 'p' || (side === 'a' && h < 6) || h === 12 ? 12 : 0)) * 60 + mi, sure: false };
}
const hhmm = (v) => `${String(Math.floor(v / 60)).padStart(2, '0')}:${String(v % 60).padStart(2, '0')}`;
function hoursJob(s, it) {
  const t = low(s).replace(/\b(\d{1,2})\.(\d\d)\b/g, '$1:$2').replace(/\bo'?clock\b/g, ''), days = daysIn(t);
  const word = /\b(hours?|open(?:s|ing)?|clos(?:e|es|ed|ing)|shut)\b/.test(t), noDays = t.replace(new RegExp(`\\b${D}(?![a-z])`, 'g'), ' ').replace(/\b[27]4?\s*(?:\/|days)\s*7?\b/g, ' ');
  if (/\b(24\s*\/\s*7|24 hours|day and night|around the clock)\b/.test(t) && (word || days.length)) return { hours: '24/7', note: '' };
  const range = new RegExp(`(?:${TIME})\\s*(?:-|\u2013|to|till?|until)\\s*(?:${TIME})`).exec(noDays), closed = /\b(closed|shut|not open|off)\b/.test(t) && !range;
  if (!word && !(days.length && range)) return null;
  const parts = t.replace(/^.*?\bhours?\b[^:]{0,20}:\s*/, '').split(/\s*[,;]\s*|\s+and\s+/), hasTime = new RegExp(`(?:${TIME})\\s*(?:-|\u2013|to|till?|until)\\s*(?:${TIME})|\\b(closed|off|shut)\\b`);
  if (parts.filter((x) => hasTime.test(x)).length > 1) {   // "Mon-Fri 7-5, Sat 8-12, Sun closed": one after the other, days without a time belong to the next one
    let tmp = it, wait = '', n = ''; for (const x of parts) { wait += ' ' + x; if (!hasTime.test(x)) continue; const q = daysIn(wait).length ? hoursJob('open ' + wait.trim(), tmp) : null; if (!q) return null; tmp = { ...tmp, hours: q.hours }; n = n || q.note; wait = ''; }
    return wait.trim() ? null : { hours: tmp.hours, note: n ? 'Morning and afternoon were not written. Check the times.' : '' };
  }
  const old = parseHours(it.hours), rows = old ? old.map((r) => (r.always ? { closed: false, open: '00:00', close: '24:00' } : { ...r })) : DAYS.map(() => ({ closed: false, open: '', close: '' }));
  const openDays = rows.map((r, i) => (!r.closed && r.open ? i : -1)).filter((i) => i >= 0), on = days.length ? days : openDays.length ? openDays : [0, 1, 2, 3, 4]; let note = '';
  if (closed) { if (!days.length) return null; on.forEach((i) => { rows[i] = { closed: true, open: '', close: '' }; }); } else if (range) {
    const a = toMin(range.slice(0, 5), 'a'), b = toMin([0, ...range.slice(5, 9)], 'p'); if (!a || !b) return null; if (range[7] && !range[3] && !range[4] && a.v >= b.v) a.v %= 720;
    if (range[3] === 'p' && !b.sure && b.v < a.v) return null; if (a.v >= b.v) return null; on.forEach((i) => { rows[i] = { closed: false, open: hhmm(a.v), close: hhmm(b.v) }; });
    if (!a.sure || !b.sure) note = `Read as ${clock(hhmm(a.v))} to ${clock(hhmm(b.v))}. Check it.`;
  } else {
    const one = new RegExp(`\\b(open(?:s|ing)?|clos(?:e|es|ing)|until|till?|from|at)\\b[^\\d]{0,24}(?:${TIME})`).exec(noDays); if (!one) return null;
    const late = /\b(clos(?:e|es|ing)|until|till?)\b/.test(noDays.slice(0, one.index + one[0].length)), x = toMin([0, ...one.slice(2, 6)], late ? 'p' : 'a'); if (!x || !on.every((i) => rows[i].open)) return null;
    on.forEach((i) => { rows[i][late ? 'close' : 'open'] = hhmm(x.v); }); if (on.some((i) => rows[i].open >= rows[i].close)) return null; if (!x.sure) note = `Read as ${clock(hhmm(x.v))}. Check it.`;
  }
  const h = hoursString(rows); return h ? { hours: h, note, some: rows.some((r) => !r.closed && !r.open) ? 'The other days are not known yet. Ask for them.' : !days.length && !closed && openDays.length ? 'On the days they are open now.' : '' } : null;
}
/** "closed Dec 24", "closed for Christmas", "closed July 3 to July 5" -> a line on top of the site that goes away by itself */
function dateIn(s, today) {
  const t = low(s), y = +today.slice(0, 4), iso = (yy, m, d) => { const x = new Date(Date.UTC(yy, m, d, 12)); return x.getUTCMonth() === m ? x.toISOString().slice(0, 10) : ''; }, next = (m, d) => { const a = iso(y, m, d); return a && a >= today ? a : iso(y + 1, m, d); };
  const re = new RegExp(`\\b(?:${M}\\s+(\\d{1,2})(?:st|nd|rd|th)?|(\\d{1,2})/(\\d{1,2}))(?!\\d)`, 'g'), ds = [...t.matchAll(re)].map((m) => (m[1] ? next(MONTHS.findIndex((x) => x.startsWith(m[1])), +m[2]) : next(+m[3] - 1, +m[4]))).filter(Boolean);
  if (ds.length === 1) { const m = new RegExp(`${M}\\s+\\d{1,2}(?:st|nd|rd|th)?\\s*(?:-|\u2013|to|through|and|until)\\s*(\\d{1,2})(?!\\d|:|\\s*[ap]m)`).exec(t); if (m) ds.push(ds[0].slice(0, 8) + m[2].padStart(2, '0')); }
  if (!ds.length) for (const [re2, m, d] of [[/christmas eve/, 11, 24], [/christmas/, 11, 25], [/new year'?s? eve/, 11, 31], [/new year/, 0, 1], [/(4th|fourth) of july|independence day/, 6, 4], [/veterans/, 10, 11]]) if (re2.test(t)) { ds.push(next(m, d)); break; }
  if (!ds.length && /thanksgiving/.test(t)) for (const yy of [y, y + 1]) { const w = new Date(Date.UTC(yy, 10, 1, 12)).getUTCDay(), d = iso(yy, 10, 1 + ((4 - w + 7) % 7) + 21); if (d >= today) { ds.push(d); break; } }
  if (!ds.length && /\btomorrow\b/.test(t)) ds.push(new Date(Date.parse(today + 'T12:00:00Z') + 864e5).toISOString().slice(0, 10)); if (!ds.length && /\btoday\b/.test(t)) ds.push(today);
  return ds.sort();
}
const longDay = (d) => new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });

// ------------------------------------------------------------------------------------------------ one request
const words = (s) => low(s).replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter((w) => w.length > 2 && !['the', 'and', 'our', 'for', 'service', 'services', 'work'].includes(w)).map((w) => w.replace(/(ing|s)$/, ''));
function svcIndex(it, name) { const a = words(name); if (!a.length) return -1; let best = -1, sc = 0; it.services.forEach((x, i) => { const b = words(x[0]), n = a.filter((w) => b.includes(w)).length / Math.max(a.length, b.length); if (n > sc) { sc = n; best = i; } }); return sc >= 0.5 ? best : -1; }
const listOf = (s) => trim(s).split(/\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*/i).map(trim).filter(Boolean);
const isTown = (s) => /^[A-Z][\w.']*(?:\s+[A-Z][\w.']*){0,3}$/.test(s);

function one(s, it, o) {
  const t = low(s), S = it.site || (it.site = {}); let m;
  const chg = (what, from, to, at, note = '') => ({ what, from: from || 'nothing', to: to || 'nothing', at, note });
  const text = (v) => { const w = needsProof(v); return w.length ? `The text says "${w[0].trim()}". Ask for proof before this goes live.` : ''; };
  // pictures: the machine needs the file, so it asks for it
  if (/\b(photos?|pictures?|pics?|images?|logo)\b/.test(t) && !/\b(text|headline|caption)\b/.test(t)) {
    if (/\b(remove|delete|take (?:off|down|out)|get rid)\b/.test(t)) return { photo: 'remove', what: 'Take a picture off the site' };
    return { photo: /\blogo\b/.test(t) ? 'logo' : 'swap', place: /\b(top|first|main|big|front|cover|hero)\b/.test(t) ? 'first' : '', what: /\blogo\b/.test(t) ? 'New logo' : /\badd\b/.test(t) ? 'Add a picture' : 'New picture' };
  }
  // a single day off
  if (/\b(closed|close|shut|not open|off|vacation|holiday|away)\b/.test(t)) {
    const d = dateIn(s, o.today); if (d.length) { const a = d[0], z = d[d.length - 1], n = a === z ? `Closed ${longDay(a)}` : `Closed ${longDay(a)} to ${longDay(z)}`, was = S.notice; S.notice = n; S.notice_until = z; return chg('Line at the top', was, n, 'notice', `It goes away by itself after ${longDay(z)}.`); }
  }
  if (/\b(remove|delete|take off|take down)\b.*\b(notice|banner|line at the top|closed line)\b/.test(t) && S.notice) { const was = S.notice; delete S.notice; delete S.notice_until; return chg('Line at the top', was, 'gone', 'notice'); }
  if ((m = /\b(?:notice|banner)\b[^:"\u201c]*(?::|say(?:s|ing)?)\s*(.+)$/i.exec(s))) { const was = S.notice, n = quoted(m[1]).slice(0, 140); S.notice = n; delete S.notice_until; return chg('Line at the top', was, n, 'notice', text(n)); }
  // phone, email, web address
  const tel = /(?:\+?1[\s.-]?)?\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b/.exec(s);
  if (tel && phoneDigits(tel[0])) { const all = s.match(/(?:\+?1[\s.-]?)?\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b/g), p = cleanPhone(all[all.length - 1]), was = it.phone; it.phone = p; return chg('Phone number', was, p, 'phone', 'Call it once before you approve.'); }
  const em = (s.match(/[^\s,;<>()"]+@[^\s,;<>()"]+\.[a-z]{2,}/gi) || []).pop(); if (em && emailOk(em)) { const was = it.email; it.email = em; return chg('Email for messages', was, em, 'form', 'Shoppers do not see it. The form sends there.'); }
  if ((m = /\b(?:web ?site address|web address|domain)\b.*?\b((?:[a-z0-9-]+\.)+[a-z]{2,})\b/i.exec(s))) { const was = it.domain; it.domain = low(m[1]).replace(/^www\./, ''); delete it.needdomain; return chg('Web address', was, it.domain, ''); }
  // changing words that were quoted: "old" to "new"
  if ((m = /["\u201c]([^"\u201d]{2,300})["\u201d]\s*(?:to|with|into|by|for|->|=>)\s*["\u201c]([^"\u201d]{1,300})["\u201d]/i.exec(s))) return reword(m[1], m[2]);
  if ((m = /\b(?:business |company |shop )?name\s+(?:is now|is|to|should be|:)\s*:?\s*(.+)$/i.exec(s)) && !/\b(service|domain|file)\b/.test(t)) { const was = it.name, v = quoted(trim(m[1])).slice(0, 80); if (v.length > 1) { it.name = v; return chg('Business name', was, v, 'headline', 'The proposal and the invoice use the new name too.'); } }
  // address
  if ((m = /\b(?:moved to|new address(?: is|:)?|address (?:is(?: now)?|to|:)|(?:located|find us) at)\s*:?\s*(\d+\s+[^\n]+)$/i.exec(s))) {
    const p = trim(m[1]).split(/\s*,\s*/), was = [it.address, it.town, it.state, it.zip].filter(Boolean).join(', '); it.address = p[0]; const z = /\b([A-Z]{2})?\s*(\d{5})\b/.exec(p.slice(1).join(' ')); if (p[1] && isTown(p[1])) it.town = p[1]; if (z) { it.zip = z[2]; if (z[1]) it.state = z[1]; }
    return chg('Address', was, [it.address, it.town, it.state, it.zip].filter(Boolean).join(', '), 'address', it.zip && !z ? 'Check the ZIP code: they did not write one.' : ''); }
  // the big words at the top, the about text, the short line
  if ((m = /\b(headline|big (?:text|words|line)|title at the top|main (?:text|line|title)|top (?:text|line))\b.*?(?:\bto\b|:|\bsays?\b|\bbe\b|\bread\b)\s*:?\s*(.+)$/i.exec(s))) { const was = S.headline || 'the words of the draft', v = quoted(trim(m[2]) === m[2].trim() ? m[2] : m[2].trim().replace(/^["\u201c]|["\u201d]$/g, '')).slice(0, 90); S.headline = v; return chg('Big words at the top', was, v, 'headline', text(v)); }
  if ((m = /\babout(?: us)?(?: text| page| section)?\s*(?:\bto\b|:|\bshould (?:say|read)\b|\bsays?\b)\s*:?\s*(.{12,})$/i.exec(s))) { const was = it.about, v = quoted(m[1]).slice(0, 1200); it.about = v; return chg('About text', was, v, 'about', text(v)); }
  if ((m = /\b(?:tagline|slogan|short line)\b.*?(?:\bto\b|:|\bsays?\b)\s*:?\s*(.+)$/i.exec(s))) { const was = it.tagline, v = quoted(m[1]).slice(0, 120); it.tagline = v; return chg('Short line', was, v, 'about', text(v)); }
  // a flagship look: the license line, and a price that stands on the first page (the heater choices, the yearly check)
  if ((m = /\blicen[sc]e(?: (?:number|line|no\.?))?\s*(?:\bis(?: now)?\b|\bto\b|:|#)\s*:?\s*(.+)$/i.exec(s)) && /\d/.test(m[1])) { const was = S.license, v = quoted(trim(m[1])).slice(0, 80); S.license = v; return chg('License line', was, v, 'address', 'Look the number up before this goes live.'); }
  if (/\$\s?\d/.test(s) && o.labels.length) { const n = words(t.replace(/\$[\s\d,.]+/g, ' ')), k = o.labels.find((l) => { const w = words(l); return w.length && w.every((x) => n.includes(x)); }); if (k) { const v = `${/\b(from|starts?|starting)\b/.test(t) ? 'From ' : ''}${/\$\s?\d[\d,]*(?:\.\d\d)?/.exec(s)[0].replace(/\s/g, '')}`, was = ((S.prices || []).find((x) => x[0] === k) || [])[1]; S.prices = (S.prices || []).filter((x) => x[0] !== k).concat([[k, v]]); return chg('Price: ' + k, was, v, ''); } }
  // the price of one service
  if ((m = /\$\s?(\d[\d,]*(?:\.\d\d)?)/.exec(s))) {
    const i = svcIndex(it, t.replace(m[0], ' ').replace(/\b(price|cost|costs|starts?|from|at|is|now|change|to|of|for|set|make|per|hour|fee)\b/g, ' ')); if (i < 0) return null;
    const x = it.services[i], was = x[1], from = /\b(from|starts?|starting)\b/.test(t), hr = /\b(per|an|a) hour\b/.test(t) ? ' an hour' : '', line = `${from ? 'From' : 'Price:'} $${m[1]}${hr}.`, base = was.replace(/\s*(?:From|Price:) \$[\d,.]+(?: an hour)?\.?/g, '').trim();
    it.services[i] = [x[0], (base ? base.replace(/[^.!?]$/, '$&.') + ' ' : '') + line]; return chg(x[0], was, it.services[i][1], 'services'); }
  // hours of every week
  const h = hoursJob(s, it); if (h) { const was = hoursNice(it.hours); if (h.hours === it.hours) return chg('Opening hours', was, was, 'hours', 'They already say this.'); it.hours = h.hours; return chg('Opening hours', was, hoursNice(h.hours), 'hours', [h.note, h.some].filter(Boolean).join(' ')); }
  // towns
  const inAreas = (x) => it.areas.findIndex((a) => low(a) === low(x));
  if ((m = /\b(?:remove|delete|drop|take)\s+(.+?)\s+(?:off|out|from)?\s*(?:of\s+)?(?:from\s+)?(?:the\s+|our\s+)?(?:list of\s+)?(?:towns?|areas?|places)\b/i.exec(s)) || (m = /\b(?:no longer|don'?t|do not|stopped?)\s+(?:serve|serving|work(?:ing)? in|go(?:ing)? to|cover(?:ing)?)\s+(.+)$/i.exec(s))) {
    const gone = listOf(m[1]).filter((x) => inAreas(x) >= 0); if (gone.length) { const was = it.areas.join(', '); it.areas = it.areas.filter((a) => !gone.some((g) => low(g) === low(a))); return chg('Towns', was, it.areas.join(', '), 'areas'); } }
  if ((m = /\b(?:we|i)\s+(?:also\s+|now\s+)*(?:serve|cover|work in|go to|come to)\s+(.+?)(?:\s+(?:too|now|as well))?$/i.exec(s)) || (m = /\badd\s+(.+?)\s+(?:to|as)\s+(?:the\s+|our\s+|a\s+)?(?:list of\s+)?(?:towns?|areas?|places|service area)\b/i.exec(s)) || (m = /\badd (?:the )?(?:towns?|areas?)\s*:?\s*(?:of\s+)?(.+)$/i.exec(s))) {
    const add = listOf(m[1]).filter((x) => isTown(x) && inAreas(x) < 0); if (add.length) { const was = it.areas.join(', '), room = Math.max(0, 12 - it.areas.length); it.areas = it.areas.concat(add.slice(0, room)); return room ? chg('Towns', was, it.areas.join(', '), 'areas', add.length > room ? 'The list holds 12 towns.' : '') : null; } }
  // services
  if ((m = /\b(?:remove|delete|drop|take (?:off|out|down)|no longer (?:do|offer)|don'?t (?:do|offer)|do not (?:do|offer)|stopp?e?d? (?:doing|offering))\s+(.+?)(?:\s+(?:from|off)\s+.*|\s+(?:any ?more|service|as a service))?$/i.exec(s))) {
    const i = svcIndex(it, m[1]); if (i >= 0) { const was = it.services[i][0]; if (it.services.length < 2) return null; it.services.splice(i, 1); return chg('Services', was, 'gone', 'services'); } }
  if ((m = /\b(?:rename|change|call)\s+(.+?)\s+(?:to|into)\s+(.+)$/i.exec(s))) { const i = svcIndex(it, m[1]), v = quoted(trim(m[2])); if (i >= 0 && v.length <= 60) { const was = it.services[i][0]; it.services[i] = [cap(v), it.services[i][1]]; return chg('Service name', was, cap(v), 'services', text(v)); } }
  if ((m = /\b(?:for|under|at|the text (?:for|of|under))\s+(.+?),?\s+(?:say|write|put|should say|to say)\s*:?\s*(.+)$/i.exec(s))) { const i = svcIndex(it, m[1]); if (i >= 0) { const was = it.services[i][1], v = quoted(m[2]).slice(0, 200); it.services[i] = [it.services[i][0], v]; return chg(it.services[i][0], was, v, 'services', text(v)); } }
  if ((m = /\badd\s+(?:a\s+|the\s+)?(?:new\s+)?services?\s*:?\s*(?:called\s+)?(.+)$/i.exec(s)) || (m = /\badd\s+(.+?)\s+(?:to|as)\s+(?:the\s+|our\s+|a\s+)?(?:list of\s+)?services?\b\.?(.*)$/i.exec(s)) || (m = /\b(?:we|i)\s+(?:also|now)\s+(?:also\s+|now\s+)?(?:do|offer|install|repair|fix)\s+(.+)$/i.exec(s))) {
    const [n, ...r] = quoted(m[1]).split(/\s*(?::|\s-\s|\u2013|\u2014)\s*/), name = cap(trim(n)).slice(0, 60), line = cap(quoted(r.join(', ') || (m[2] || '').replace(/^[\s:,.-]+/, ''))).slice(0, 200);
    if (name && svcIndex(it, name) < 0) { if (it.services.length >= 6) return { full: `The list holds 6 services. Which one should make room for ${name}?` }; it.services.push([name, line]); return chg('New service', '', name + (line ? ': ' + line : ''), 'services', [text(name + ' ' + line), line ? '' : 'One sentence about it would help.'].filter(Boolean).join(' ')); } }
  // the last try: "change X to Y", when X stands on the page word for word
  if ((m = /\b(?:change|replace)\s+(.+?)\s+(?:to|with|into)\s+(.+)$/i.exec(s))) return reword(trim(m[1]), quoted(m[2]));
  return null;

  function reword(a, b) {
    a = quoted(a); b = quoted(b); if (!a || !b || a === b) return null; const note = text(b); let hit = '';
    const sw = (v) => { if (v && v.includes(a)) { hit = 'x'; return v.split(a).join(b); } return v; };
    const L = { tagline: 'about', about: 'about' }; for (const k of Object.keys(L)) { const n = sw(it[k]); if (n !== it[k]) { it[k] = n; return chg('Words', a, b, L[k], note); } }
    it.services = it.services.map((x) => [sw(x[0]), sw(x[1])]); if (hit) return chg('Words', a, b, 'services', note);
    if (S.headline && S.headline.includes(a)) { S.headline = sw(S.headline); return chg('Words', a, b, 'headline', note); }
    if (o.page && o.page.includes(a) && a.length > 3) { S.words = (S.words || []).filter((x) => x[0] !== a).concat([[a, b]]); return chg('Words', a, b, '', note); }
    return null;
  }
}

/** the whole message. page = the words that stand on the site now (so "change X to Y" can be checked) */
export function read(text, intake, o = {}) {
  const next = toIntake(JSON.parse(JSON.stringify(intake))), done = [], left = [], need = [], opt = { today: o.today || new Date().toISOString().slice(0, 10), page: o.page || '', labels: ['Repair it', 'Same size, new tank', 'A bigger one'].filter((l) => (o.page || '').includes(l)).concat(/A short visit before/.test(o.page || '') ? ['Yearly check'] : []) }; next.site = next.site || {};
  for (const s of split(text)) {
    const before = JSON.stringify(next); let r = null; try { r = one(s, next, opt); } catch { r = null; }
    if (r && r.photo) need.push({ ...r, said: s }); else if (r && r.full) { left.push(r.full); } else if (r) done.push({ ...r, said: s }); else { Object.assign(next, JSON.parse(before)); left.push(s); }
  }
  if (!Object.keys(next.site).length) delete next.site;
  return { done, left, need, next };
}
