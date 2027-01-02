/* JARVIS in the Claude app: days and hours (2027-01-02). Code counts them, never a model: "friday at 3" is worked out here, and every date he is shown has its weekday
 * from here. Dates are "YYYY-MM-DD", times "HH:MM", both in his own time zone. Pure. */
const DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MON = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'], two = (n) => String(n).padStart(2, '0');
export const zone = (tz) => { if (tz) return tz; try { return Intl.DateTimeFormat().resolvedOptions().timeZone || 'America/New_York'; } catch (e) { return 'America/New_York'; } };
export function local(ms, tz) { const p = {}; for (const x of new Intl.DateTimeFormat('en-CA', { timeZone: zone(tz), year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(ms))) p[x.type] = x.value; return { date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}` }; }
export const isDate = (d) => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(String(d || '')); if (!m) return false; const x = new Date(`${d}T12:00:00Z`); return !isNaN(x) && x.toISOString().slice(0, 10) === d; }, isTime = (t) => /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(String(t || ''));
export const plus = (d, n) => new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10), dow = (d) => new Date(d + 'T12:00:00Z').getUTCDay(), mins = (t) => +t.slice(0, 2) * 60 + +t.slice(3), clockOf = (m) => `${two(Math.floor(m / 60))}:${two(m % 60)}`;
const Up = (s) => s[0].toUpperCase() + s.slice(1);
export const dayName = (d) => Up(DAYS[dow(d)]), nice = (d, year) => `${dayName(d)}, ${Up(MON[+d.slice(5, 7) - 1])} ${+d.slice(8)}${year ? ', ' + d.slice(0, 4) : ''}`;
export const h12 = (t) => { const h = +t.slice(0, 2), m = t.slice(3); return `${h % 12 || 12}${m === '00' ? '' : ':' + m} ${h < 12 ? 'AM' : 'PM'}`; }, span = (a, b) => { const x = h12(a), y = h12(b); return x.slice(-2) === y.slice(-2) ? `${x.slice(0, -3)}-${y}` : `${x} - ${y}`; };
/** the moment in UTC of a wall clock in his zone */
export function utc(d, t, tz) { const want = Date.parse(`${d}T${t || '00:00'}:00Z`); let ms = want; for (let i = 0; i < 3; i++) { const l = local(ms, tz), off = Date.parse(`${l.date}T${l.time}:00Z`) - want; if (!off) break; ms -= off; } return new Date(ms).toISOString(); }

const DAYRX = '(?:(?:on |by |for |this |next |coming )*)';
/** the first day and hour a sentence names -> { date, time, end, rest } ; '' where it names none; rest = the sentence without them */
export function when(text, now, tz) {
  const L = local(now, tz), out = { date: '', time: '', end: '', rest: String(text || '') }; let m; const take = (x) => { out.rest = (out.rest.slice(0, x.index) + ' ' + out.rest.slice(x.index + x[0].length)).replace(/\s+/g, ' ').trim(); };
  const near = (mo, day, y) => { let yr = y || +L.date.slice(0, 4), d = `${yr}-${two(mo)}-${two(day)}`; if (!y && isDate(d) && d < L.date) d = `${yr + 1}-${two(mo)}-${two(day)}`; return isDate(d) ? d : ''; };
  if ((m = new RegExp(`\\b${DAYRX}(today|tonight|tomorrow|the day after tomorrow)\\b`, 'i').exec(out.rest))) { const w = m[1].toLowerCase(); out.date = plus(L.date, w === 'tomorrow' ? 1 : /after/.test(w) ? 2 : 0); take(m); }
  else if ((m = new RegExp(`\\b${DAYRX}(${MON.map((x) => x.slice(0, 3)).join('|')})[a-z]*\\.? (\\d{1,2})(?:st|nd|rd|th)?(?:,? (20\\d\\d))?\\b`, 'i').exec(out.rest))) { out.date = near(MON.findIndex((x) => x.startsWith(m[1].toLowerCase())) + 1, +m[2], +m[3] || 0); if (out.date) take(m); }
  else if ((m = new RegExp(`\\b${DAYRX}(\\d{1,2})/(\\d{1,2})(?:/(20\\d\\d))?\\b`, 'i').exec(out.rest))) { out.date = near(+m[1], +m[2], +m[3] || 0); if (out.date) take(m); }
  else if ((m = new RegExp(`\\b((?:on |by |for |this |next |coming )*)(${DAYS.map((x) => x.slice(0, 3)).join('|')})(?:nesday|rsday|urday|sday|day|s|rs|r)?\\b`, 'i').exec(out.rest)) && /^(?:sun|mon|tue|tues|wed|thu|thur|thurs|fri|sat)$|day$/i.test(m[2] + m[0].slice(m[1].length + 3)) && (/day$/i.test(m[0]) || m[1] || /^\s*(?:$|[,.]|at\b|from\b|\d|noon)/i.test(out.rest.slice(m.index + m[0].length)) && !/\b(?:the|i|he|she|we|they|a)\s+$/i.test(out.rest.slice(0, m.index)))) {
    const k = DAYS.findIndex((x) => x.startsWith(m[2].toLowerCase())), d0 = dow(L.date); let n = (k - d0 + 7) % 7; if (!n) n = /\bthis\b/i.test(m[1]) ? 0 : 7; if (/\bnext\b/i.test(m[1]) && n < 7 && k > d0 && d0 !== 0) n += 7; out.date = plus(L.date, n); take(m); }
  const T = '(\\d{1,2})(?::([0-5]\\d))?\\s*(a\\.?m\\.?|p\\.?m\\.?)?', to24 = (h, mi, ap, pm) => { h = +h; if (h > 24 || (ap && (h > 12 || !h))) return ''; if (ap) h = (h % 12) + (/^p/i.test(ap) ? 12 : 0); else if (h < 12 && (pm || (h >= 1 && h <= 7))) h += 12; return h > 23 ? '' : `${two(h)}:${mi || '00'}`; };
  if ((m = new RegExp(`\\b(?:from |at |@ ?)?${T}\\s*(?:-|to|until|till)\\s*${T}(?![\\d/%])\\b`, 'i').exec(out.rest)) && (m[3] || m[6] || m[2] || m[5] || /^(?:from|at|@)/i.test(m[0]))) { const b = to24(m[4], m[5], m[6]), a = to24(m[1], m[2], m[3] || (m[6] && +m[1] <= +m[4] && +m[1] !== 12 ? m[6] : '')); if (a && b && mins(b) > mins(a)) { out.time = a; out.end = b; take(m); } }
  if (!out.time && (m = new RegExp(`\\b(?:at |@ ?|by |around )${T}(?![\\d/%])(?:\\s*o'?clock)?(?=\\W|$)|\\b(\\d{1,2})(?::([0-5]\\d))?\\s*(a\\.?m\\b\\.?|p\\.?m\\b\\.?)|\\b(\\d{1,2}):([0-5]\\d)\\b`, 'i').exec(out.rest))) { const t = m[1] ? to24(m[1], m[2], m[3]) : m[4] ? to24(m[4], m[5], m[6]) : to24(m[7], m[8], ''); if (t) { out.time = t; take(m); } }
  if (!out.time && (m = /\b(?:at |around )?(noon|midday)\b/i.exec(out.rest))) { out.time = '12:00'; take(m); }
  if (out.time && !out.date) out.date = mins(out.time) > mins(L.time) ? L.date : plus(L.date, 1);
  out.rest = out.rest.replace(/\s+([,.?!])/g, '$1').replace(/[\s,]+$/, '').trim(); return out;
}
