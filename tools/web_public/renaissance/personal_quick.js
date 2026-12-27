/* PERSONAL > QUICK ADD (team wave 12-25): a few typed words -> a shift, a bill, a date or a note. Pure text in, plain record out:
 * no storage, no page, no request. personal.js shows the answer in words before anything is saved.
 *   parseQuick('Work Mon to Fri 9-5', '2026-12-25')  -> { kind: 'shift', rec: {...} }
 *   parseQuick('Rent 1450 the 1st', day)             -> { kind: 'bill',  rec: {...} }
 *   parseQuick('Passport Jun 3', day)                -> { kind: 'date',  rec: {...} }
 *   parseQuick('Return the ladder', day)             -> { kind: 'note',  rec: { text } }
 *   something missing                                -> { kind, need: 'what to type', ask: 'day' when only the day is missing }
 * want = 'shift' | 'bill' | 'date' when he tapped that chip first; nowHm = 'HH:MM' (a shift already over today means tomorrow). */
const pad = (n) => String(n).padStart(2, '0');
const parse = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const plus = (s, n) => { const d = parse(s); d.setDate(d.getDate() + n); return iso(d); };
const real = (y, m, d) => { const x = new Date(y, m - 1, d); return x.getMonth() === m - 1 && x.getDate() === d ? iso(x) : ''; };
const MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split(' '), DAYS = 'sun mon tue wed thu fri sat'.split(' ');
const M = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?';
const WD = '(sun(?:day)?s?|mon(?:day)?s?|tue(?:s|sday|sdays)?|wed(?:nesday|nesdays)?|thu(?:r|rs|rsday|rsdays)?|fri(?:day)?s?|sat(?:urday)?s?)';
const mi = (s) => MONTHS.indexOf(s.slice(0, 3).toLowerCase()) + 1, wi = (s) => DAYS.indexOf(s.slice(0, 3).toLowerCase());

/** '9', '30', 'pm' ... -> { start, end } as HH:MM, or null. No am / pm: a start of 7 to 11 is morning, the rest afternoon; the end is
 *  the first such hour after it. Hours above 12 (or 0) are read as the 24-hour clock. */
function times(h1, m1, a1, h2, m2, a2) {
  h1 = +h1; h2 = +h2; m1 = +(m1 || 0); m2 = +(m2 || 0);
  if (h1 > 23 || h2 > 24 || m1 > 59 || m2 > 59) return null;
  const ap = (h, a) => (h % 12) + (/^p/i.test(a) ? 12 : 0);
  let s, e;
  if ((h1 > 12 || h2 > 12 || h1 === 0) && !a1 && !a2) { s = h1; e = h2 % 24; }
  else {
    if (h1 > 12 || h2 > 12) return null;
    const len = (x, y) => ((y * 60 + m2) - (x * 60 + m1) + 1440) % 1440, near = (list, f) => list.find((v) => f(v) > 0 && f(v) <= 720);
    if (a1) s = ap(h1, a1); else if (a2) { e = ap(h2, a2); s = near([h1 % 12, h1 % 12 + 12], (v) => len(v, e)); } else s = h1 >= 7 && h1 <= 11 ? h1 : h1 % 12 + 12;
    if (s == null) return null;
    if (a2) e = ap(h2, a2); else e = near([h2 % 12, h2 % 12 + 12], (v) => len(s, v));
  }
  if (e == null) return null;
  const start = `${pad(s)}:${pad(m1)}`, end = `${pad(e)}:${pad(m2)}`;
  return start === end ? null : { start, end };
}
const BILL = [[/\b(rent|mortgage|hoa)\b/i, 'Housing'], [/\b(electric\w*|water|power|utilit\w+|trash|heat\w*)\b/i, 'Utilities'], [/\b(phone|internet|wifi|verizon|t-?mobile|comcast|xfinity)\b/i, 'Phone and internet'],
  [/\binsurance\b/i, 'Insurance'], [/\b(netflix|spotify|hulu|disney|prime|icloud|youtube|gym|subscription|claude|chatgpt)\b/i, 'Subscriptions'], [/\b(loan|credit|card|student)\b/i, 'Loans and cards'], [/\b(car|gas|parking|toll\w*)\b/i, 'Car']];
const DATE = [[/\b(birthday|bday)\b/i, 'Birthday'], [/\blicen[cs]e\b/i, 'Licence'], [/\bregistration\b/i, 'Registration'], [/\binsurance\b/i, 'Insurance'], [/\bpassport\b/i, 'Passport'], [/\blease\b/i, 'Lease']];
const guess = (list, s) => { const x = list.find(([re]) => re.test(s)); return x ? x[1] : ''; };

export function parseQuick(text, today, want, nowHm) {
  const src = String(text == null ? '' : text).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/[\u2013\u2014]/g, '-').replace(/\s+/g, ' ').trim().slice(0, 200);
  if (!src) return null;
  /* the way he would say it: noon, midnight, the first of the month */
  let s = ' ' + src.replace(/\b(?:12 ?)?noon\b/gi, '12pm').replace(/\b(?:12 ?)?midnight\b/gi, '12am').replace(/\b(?:the )?first (?:day )?of (?:the|each|every) month\b/gi, 'the 1st every month') + ' ', m;
  const eat = (re) => { const x = re.exec(s); if (x) s = s.slice(0, x.index) + ' ' + s.slice(x.index + x[0].length); return x; };

  /* how often; 'every 6 months' is not a choice the bills list has, so it is saved once with the words kept in its name (never '$6 every month') */
  let every = '', gap = '';
  if ((m = eat(/\bevery (?:(\d{1,2})|(?:an)?other) (day|week|month|year)s?\b/i)) && +(m[1] || 2) > 1) { every = 'once'; gap = `every ${m[1] || 2} ${m[2].toLowerCase()}s`; }
  else if (m) every = m[2].toLowerCase() === 'day' ? '' : m[2].toLowerCase();
  else if (eat(/\b(?:every|each|per|a) month\b|\bmonthly\b/i)) every = 'month';
  else if (eat(/\b(?:every|each|per|a) year\b|\b(?:yearly|annual|annually)\b/i)) every = 'year';
  else if (eat(/\b(?:every|each|per|a) week\b|\bweekly\b/i)) every = 'week';
  else if (eat(/\b(?:just )?once\b|\bone[- ]time\b/i)) every = 'once';
  const autopay = !!eat(/\bauto-?pay\b/i);

  /* a real date */
  let date = '', loose = false; const y0 = +today.slice(0, 4), next = (mo, d) => { const a = real(y0, mo, d); return a && a >= today ? a : real(y0 + 1, mo, d) || a; };
  const year = (y) => (y.length === 2 ? 2000 + +y : +y);
  if ((m = eat(/\b(?:the )?(?:end|last day) of (?:the |each |every )?month\b/i))) { const t = parse(today); date = iso(new Date(t.getFullYear(), t.getMonth() + 1, 0)); }
  else if ((m = eat(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/))) date = real(+m[1], +m[2], +m[3]);
  else if ((m = eat(/\b(\d{1,2})\/(\d{1,2})(?:\/(\d{4}|\d{2}))?\b/))) date = m[3] ? real(year(m[3]), +m[1], +m[2]) : next(+m[1], +m[2]);
  else if ((m = eat(new RegExp(`\\b${M} (\\d{1,2})(?:st|nd|rd|th)?(?!\\d|:|\\s*[ap]m\\b)(?:,? (20\\d{2}))?\\b`, 'i')))) date = m[3] ? real(+m[3], mi(m[1]), +m[2]) : next(mi(m[1]), +m[2]);
  else if ((m = eat(new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)?(?: of)? ${M}(?:,? (20\\d{2}))?(?=[ ,.])`, 'i')))) date = m[3] ? real(+m[3], mi(m[2]), +m[1]) : next(mi(m[2]), +m[1]);
  else if ((m = eat(/\b(today|tonight|tomorrow|tmrw)\b/i))) { date = /^to[dn]/i.test(m[1]) ? today : plus(today, 1); loose = true; }
  else if ((m = eat(/\bin (\d{1,3}) (day|week)s?\b/i))) { date = plus(today, +m[1] * (/^w/i.test(m[2]) ? 7 : 1)); loose = true; }
  else if ((m = eat(/\b(?:the )?(\d{1,2})(?:st|nd|rd|th)\b/i) || eat(/\b(?:due|by)(?: on)?(?: the)? (3[01]|[12]\d|[1-9])(?![\w.:\/]|,\d| ?-| (?:[ap]m|to|till|until|dollars|bucks)\b)/i) || eat(/\b(?:on(?: the)?|the) (3[01]|[12]\d|[1-9])(?= *[,.]? *$)/i)) && +m[1] >= 1 && +m[1] <= 31) {
    const t = parse(today); for (let i = 0; i < 13 && !date; i++) { const q = new Date(t.getFullYear(), t.getMonth() + i, 1), x = real(q.getFullYear(), q.getMonth() + 1, +m[1]); if (x && x >= today) date = x; }
  }
  else if (!new RegExp(`\\b${WD}\\b`, 'i').test(s)) {                                          /* the days people call by name */
    const H = [[/\bnew year'?s? eve\b/i, 12, 31], [/\bnew year'?s?(?: day)?\b/i, 1, 1], [/\b(?:christmas|xmas) eve\b/i, 12, 24], [/\b(?:christmas|xmas)(?: day)?\b/i, 12, 25],
      [/\bvalentine'?s?(?: day)?\b/i, 2, 14], [/\bhalloween\b/i, 10, 31], [/\bjuneteenth\b/i, 6, 19], [/\bthanksgiving(?: day)?\b/i, 11, 0]];
    const tg = (y) => { const w = new Date(y, 10, 1).getDay(); return real(y, 11, 1 + ((4 - w + 7) % 7) + 21); };
    for (const [re, mo, d] of H) { m = re.exec(s); if (m) { date = d ? next(mo, d) : tg(y0) >= today ? tg(y0) : tg(y0 + 1); loose = true; if (/\b(?:work|working|shift)\b/i.test(s)) eat(re); break; } }
  }
  const hadDate = !!m, night = /\btonight\b/i.test(src);

  /* weekdays: a range, 'weekdays', a list, or one day */
  let days = [], repeat = false, later = false;
  if ((m = eat(new RegExp(`\\b${WD}\\s*(?:-|to|thru|through)\\s*${WD}\\b`, 'i')))) { for (let i = wi(m[1]), n = 0; n < 7; i = (i + 1) % 7, n++) { days.push(i); if (i === wi(m[2])) break; } repeat = true; }
  else if (eat(/\b(?:every )?weekdays?\b/i)) { days = [1, 2, 3, 4, 5]; repeat = true; }
  else if (eat(/\b(?:every )?weekends?\b/i)) { days = [0, 6]; repeat = true; }
  else if (eat(/\b(?:every ?day|daily)\b/i)) { days = [0, 1, 2, 3, 4, 5, 6]; repeat = true; }
  else {
    const re = new RegExp(`\\b(every |each |next |this )?${WD}\\b(?:\\s*(?:,|&|\\+|and)(?= *(?:${WD})\\b))?`, 'i');
    while ((m = eat(re))) { if (/^e/i.test(m[1] || '') || /days$/i.test(m[2])) repeat = true; if (/^n/i.test(m[1] || '')) later = true; if (!days.includes(wi(m[2]))) days.push(wi(m[2])); if (days.length > 6) break; }
    if (days.length > 1 || every === 'week') repeat = repeat || days.length > 0;
  }
  days.sort();
  const nextWd = (w) => { for (let i = later ? 1 : 0; i < 8; i++) if (parse(plus(today, i)).getDay() === w) return plus(today, i); return today; };

  /* hours */
  let hrs = null;
  const T = '(\\d{1,2})(?::(\\d{2}))?\\s*(am|pm|a|p)?';
  if ((m = new RegExp(`(?:\\bfrom )?(?<![\\d$.:])${T}\\s*(?:-|to|till|until)\\s*${T}(?![\\w:])`, 'i').exec(s))) { hrs = times(m[1], m[2], m[3] || (night && !m[6] && +m[1] <= 11 ? 'pm' : ''), m[4], m[5], m[6]); if (hrs) s = s.slice(0, m.index) + ' ' + s.slice(m.index + m[0].length); }

  const tidy = (x, n) => { const t = x.replace(/\s+/g, ' ').replace(/ ([,.])/g, '$1').replace(/^[\s,.;:@-]+|[\s,;:@-]+$/g, '').replace(/^(?:(?:on|at|due|by|for|the)\b ?)+|(?: ?\b(?:on|at|due|by|for|every|is|the))+$/gi, '').trim().slice(0, n); return t.charAt(0).toUpperCase() + t.slice(1); };

  if (want === 'shift' || (!want && hrs && !/\$/.test(s))) {
    if (!hrs) return { kind: 'shift', need: 'Add the hours, like 9-5' };
    if (hadDate && !date) return { kind: 'shift', need: 'That day does not exist' };
    const place = tidy(s.replace(/\b(?:work|working|shift)\b/gi, ' '), 60);
    if (days.length && !date && repeat) return { kind: 'shift', rec: { kind: 'weekly', days, date: '', ...hrs, place, planner: true } };
    const over = !date && !days.length && nowHm && hrs.end > hrs.start && hrs.end <= nowHm;
    return { kind: 'shift', rec: { kind: 'once', days: [], date: date || (days.length ? nextWd(days[0]) : over ? plus(today, 1) : today), ...hrs, place, planner: true } };
  }
  if (hadDate && !date) return { kind: want || 'date', need: 'That day does not exist' };
  if (!date && days.length) { date = nextWd(days[0]); loose = true; }

  /* an amount: the one with a $, else the last plain number */
  let amt = null;
  const NUM = '(\\d{1,3}(?:,\\d{3})+(?:\\.\\d{1,2})?|\\d+(?:\\.\\d{1,2})?)';
  m = new RegExp(`\\$ ?${NUM}(?![\\w])`).exec(s); const cash = !!m;
  if (!m && want !== 'date') { const all = [...s.matchAll(new RegExp(`(?<![\\w.:#/-])${NUM}(?: ?(?:dollars|bucks))?(?=[ ,.;]*(?:[^\\w.:/-]|$))(?! ?[ap]m\\b)`, 'gi'))]; m = all[all.length - 1] || null; }
  const cat = guess(BILL, s) || (/\bbill\b/i.test(s) ? 'Other' : '');
  /* money coming in is a day to look forward to, not a bill to pay */
  const pay = !want && date && /\b(?:pay ?check|pay ?day|(?:got|get) paid|salary)\b/i.test(s);
  if (want === 'bill' || (!want && !pay && m && (cash || date || cat))) {
    if (!m) return { kind: 'bill', need: 'Add the amount, like 45' };
    amt = Math.round(+m[1].replace(/,/g, '') * 100) / 100;
    const name = tidy(s.slice(0, m.index) + ' ' + s.slice(m.index + m[0].length), 40);
    if (!name) return { kind: 'bill', need: 'Add what it is for' };
    if (!date) return { kind: 'bill', need: 'Add the day it is due, like the 1st', ask: 'day' };
    return { kind: 'bill', rec: { name: gap ? `${name.slice(0, 22)} (${gap})` : name, amount: amt, due: date, every: every || (repeat ? 'week' : loose ? 'once' : 'month'), cat: cat || 'Other', autopay } };
  }
  if (want === 'date' || date) {
    if (!date) return { kind: 'date', need: 'Add the day, like Jun 3', ask: 'day' };
    const name = tidy(s, 40); if (!name) return { kind: 'date', need: 'Add what it is' };
    const kind = guess(DATE, s) || 'Other';
    return { kind: 'date', rec: { name, date, kind, yearly: every === 'year' || kind === 'Birthday' || /\banniversary\b/i.test(s) } };
  }
  return { kind: 'note', rec: { text: src } };
}
