/* "tomorrow at 9", "in 20 minutes", "friday 3pm" -> a time on his clock, and the sentence without it (APPHANDS). No time in the words = { at: 0 }. */
const DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const NUM = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, 'forty five': 45, 'forty-five': 45, forty: 40, fifty: 50, sixty: 60, ninety: 90, half: 0.5, 'a couple of': 2 };
const N = '(\\d+(?:\\.\\d+)?|forty[- ]five|a couple of|' + Object.keys(NUM).filter((k) => !/ |-/.test(k)).join('|') + ')';
export const num = (w) => (w == null ? NaN : /^\d/.test(w) ? parseFloat(w) : NUM[String(w).toLowerCase()] ?? NaN);
const UNIT = { s: 1000, m: 60000, h: 3600000, d: 86400000, w: 604800000 };
/** "10 minutes", "an hour and a half" -> ms; 0 = no length in it */
export function span(t) {
  const s = ' ' + String(t || '').toLowerCase() + ' '; let ms = 0, m;
  if ((m = /\b(?:half an hour|half hour)\b/.exec(s))) ms = 1800000; else {
    const re = new RegExp('\\b' + N + '(?: |-)?(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?)\\b( and a half)?', 'g');
    while ((m = re.exec(s))) ms += (num(m[1]) + (m[3] ? 0.5 : 0)) * UNIT[m[2][0]];
  }
  return Math.round(ms);
}
export function when(text, now = Date.now()) {
  let s = ' ' + String(text || '') + ' ', day = null, h = null, mi = 0, part = '', m, rel = 0, same = false; const d0 = new Date(now), cut = (x) => { s = s.slice(0, x.index) + ' ' + s.slice(x.index + x[0].length); };
  const ymd = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()), plus = (n) => new Date(d0.getFullYear(), d0.getMonth(), d0.getDate() + n);
  if ((m = /\b(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::\d\d)?)?(?:Z|[+-]\d\d:?\d\d)?\b/.exec(s))) { cut(m); return { at: new Date(+m[1], +m[2] - 1, +m[3], +(m[4] || 9), +(m[5] || 0)).getTime(), rest: tidy(s), clock: !!m[4] }; }
  if ((m = new RegExp('\\bin (?:about )?(?:half an hour|(?:' + N + '(?: |-)?(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?)(?: and a half)?(?:,? and |,? )?)+)', 'i').exec(s))) { rel = span(m[0]); cut(m); if (rel < UNIT.d) return { at: now + rel, rest: tidy(s), clock: true }; day = ymd(new Date(now + rel)); }
  if (!day && (m = /\b(?:on )?(?:the )?day after tomorrow\b/i.exec(s))) { day = plus(2); cut(m); } else if (!day && (m = /\b(?:tomorrow|tmrw|tmr)\b/i.exec(s))) { day = plus(1); cut(m); } else if (!day && (m = /\b(today|tonight)\b/i.exec(s))) { day = plus(0); if (/night/i.test(m[1])) part = 'night'; cut(m); } else if (!day && (m = new RegExp('\\b(?:on |this |next |coming )*(' + DAYS.join('|') + '|mon|tues?|wed|thurs?|fri|sat|sun)\\b', 'i').exec(s))) {
    const w = DAYS.findIndex((x) => x.startsWith(m[1].toLowerCase().slice(0, 3))); const n = (w - d0.getDay() + 7) % 7; same = !n && !/next/i.test(m[0]); day = plus(n || (same ? 0 : 7)); cut(m);
  } else if (!day && (m = new RegExp('\\b(?:on )?(?:the )?(' + MON.join('|') + ')[a-z]*\\.? (\\d{1,2})(?:st|nd|rd|th)?\\b(?:,? (\\d{4}))?', 'i').exec(s))) { const mo = MON.indexOf(m[1].toLowerCase()); day = new Date(m[3] ? +m[3] : d0.getFullYear(), mo, +m[2]); if (!m[3] && day < ymd(d0)) day.setFullYear(day.getFullYear() + 1); cut(m); } else if (!day && (m = /\bon the (\d{1,2})(?:st|nd|rd|th)\b/i.exec(s))) { day = new Date(d0.getFullYear(), d0.getMonth(), +m[1]); if (day < ymd(d0)) day.setMonth(day.getMonth() + 1); cut(m); }
  if ((m = /\b(?:in the |this )?(morning|afternoon|evening|night)\b/i.exec(s)) && !/\bgood\s*$/i.test(s.slice(0, m.index))) { part = m[1].toLowerCase(); cut(m); }
  if ((m = /\b(?:at |by |around )?(noon|midday|midnight)\b/i.exec(s))) { h = /mid(?:night)/i.test(m[1]) ? 24 : 12; part = 'set'; cut(m); } else if ((m = /\b(?:at |by |around )?(\d{1,2})(?::(\d\d))?\s?(a\.?m\b\.?|p\.?m\b\.?)/i.exec(s)) || (m = /\b(?:at |by |around )?(\d{1,2}):(\d\d)\b/.exec(s)) || (m = /\b(?:at|by|around) (\d{1,2})(?: o'?clock)?\b(?! ?(?:%|percent|dollars?))/i.exec(s)) || (m = /\b(\d{1,2}) o'?clock\b/i.exec(s))) {
    const a = (m[3] || '').toLowerCase(); h = +m[1]; mi = +(m[2] && /^\d\d$/.test(m[2]) ? m[2] : 0); if (h > 24 || mi > 59) { h = null; } else { cut(m); if (a[0] === 'p' && h < 12) h += 12; else if (a[0] === 'a' && h === 12) h = 0; if (a) part = 'set'; }
  } else if ((m = /\bat (one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (thirty|fifteen))?(?: o'?clock)?\b/i.exec(s))) { h = num(m[1]); mi = m[2] ? num(m[2]) : 0; cut(m); }
  if (h == null && !day && !part) return { at: 0, rest: tidy(s), clock: false };
  const clock = h != null; if (h == null) h = { morning: 9, afternoon: 15, evening: 18, night: 20 }[part] ?? 9;
  else if (part !== 'set' && h < 13) { if (/afternoon|evening|night/.test(part) && h < 12) h += 12; else if (!part && h < 8 && h > 0 && day) h += 12; else if (!part && !day) { while (h < 24 && new Date(d0.getFullYear(), d0.getMonth(), d0.getDate(), h, mi).getTime() <= now) h += 12; if (h < 7) h += 12; } }
  const b = day || plus(0), at = new Date(b.getFullYear(), b.getMonth(), b.getDate(), h, mi); if (!day && at.getTime() <= now) at.setDate(at.getDate() + 1); if (same && at.getTime() <= now) at.setDate(at.getDate() + 7);
  return { at: at.getTime(), rest: tidy(s), clock };
}
const tidy = (s) => s.replace(/\s+/g, ' ').replace(/\s+([,.!?])/g, '$1').replace(/^[\s,.]+|[\s,]+$/g, '').replace(/\b(?:at|on|by|for|in)[.]?$/i, '').trim();
/** how he would say the time back */
export function sayTime(at, now = Date.now()) {
  const d = new Date(at), n = new Date(now), days = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(n.getFullYear(), n.getMonth(), n.getDate())) / 86400000), t = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).replace(':00', '');
  return (days === 0 ? 'today' : days === 1 ? 'tomorrow' : days > 1 && days < 7 ? d.toLocaleDateString('en-US', { weekday: 'long' }) : d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })) + ' at ' + t;
}
