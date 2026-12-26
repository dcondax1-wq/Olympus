/* PLANNER ADD, the pure core (p-add, wave 12-26): a sentence -> what he means; a pasted list -> rows; a calendar file (.ics) in and out.
 *
 * It sits ON TOP of plancore.js parseQuick and never replaces it: the phrases parseQuick does not know ("in 20 min", "friday morning", "on the
 * 15th", "every other friday", "passport, charger" after a colon ...) are read here first and handed on as words it does know; everything else
 * goes through parseQuick untouched, so an old sentence gives the same task as before.
 * No imports on purpose: makeCore(C) takes the page's own plancore (one copy, whatever its ?v= is) and node tests give it theirs.
 * No DOM, no clock of its own: today / minutes / ms always come in. Everything read from a file or a paste is plain text, never markup. */

export const LIMITS = { sentence: 300, lines: 200, listChars: 40000, icsBytes: 2 * 1024 * 1024, icsRows: 400, spread: 24, templates: 40 };
export const KINDS = [['task', 'Task'], ['event', 'Event'], ['priority', 'Priority'], ['goal', 'Goal'], ['win', 'Win'], ['waiting', 'Waiting']];

const pad = (n) => String(n).padStart(2, '0');
const N1 = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19 };
const N10 = { twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, ninety: 90 };
const ONES = Object.keys(N1).join('|'), TENS = Object.keys(N10).join('|');
const NUMW = `(?:(?:${TENS})(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?|${ONES})`;
const numOf = (w) => { const s = String(w).toLowerCase(); if (/^\d/.test(s)) return Number(s); if (s === 'a' || s === 'an') return 1; const p = s.split(/[ -]/); return (N10[p[0]] || 0) + (N10[p[0]] ? N1[p[1]] || 0 : N1[p[0]] || 0); };
const DAYW = 'sunday|monday|tuesday|wednesday|thursday|friday|saturday';
const DAYS = 'sun|mon|tues?|wed|thu(?:rs?)?|fri|sat';
const MONW = 'jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?';
const FULL = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
const fullDay = (w) => FULL.find((d) => d.startsWith(String(w).toLowerCase().slice(0, 3)));
const RANK = '(first|1st|second|2nd|third|3rd|fourth|4th|last)';
const PART = { morning: '09:00', afternoon: '14:00', evening: '19:00', night: '20:00', lunch: '12:00', lunchtime: '12:00' };
const FIXED = { "christmas eve": '12-24', 'christmas day': '12-25', christmas: '12-25', "new year's eve": '12-31', 'new years eve': '12-31', "new year's day": '01-01', 'new years day': '01-01', "new year's": '01-01', "valentine's day": '02-14', 'valentines day': '02-14', halloween: '10-31', 'independence day': '07-04' };

/* words that make a calendar event likely, and words that hint at an area; both are only offers he sees before anything is saved */
const EVENTISH = /\b(meeting|appointment|appt|interview|dinner|lunch|breakfast|brunch|party|wedding|flight|concert|webinar|conference|class|lesson|date night|reservation|checkup|check-up|haircut|site call|zoom call|movie|shift)\b|^(dentist|doctor|barber|vet)\b/i;
const CAL_WORDS = [['fitness', /\b(gym|workout|run|yoga|training session|lift|swim)\b/i], ['travel', /\b(flight|train to|drive to|airport|hotel)\b/i], ['appointments', /\b(appointment|appt|dentist|doctor|haircut|barber|checkup|check-up|vet)\b/i],
  ['meetings', /\b(meeting|interview|zoom|webinar|conference|site call|standup)\b/i], ['work', /\bshift\b/i], ['focus', /\b(deep work|focus block)\b/i]];
const AREA_WORDS = [['fitness', /\b(gym|workout|run|yoga|stretch|protein|steps)\b/i], ['money', /\b(rent|bill|bills|tax|taxes|bank|budget|insurance|refund|subscription|savings)\b/i],
  ['business', /\b(client|clients|proposal|proposals|invoice|invoices|website|websites|landing page|follow[- ]up|quote|lead|leads|demo)\b/i],
  ['trading', /\b(backtest|chart review|trade review|trading journal|nq|payout)\b/i], ['personal', /\b(mom|mum|dad|brother|sister|grandma|groceries|laundry|dentist|doctor|birthday|haircut|dishes|clean|dinner)\b/i], ['work', /\b(shift|boss|coworker|manager|timesheet)\b/i]];

const rankOf = (r) => (/^l/i.test(r) ? 0 : /^(first|1)/i.test(r) ? 1 : /^(s|2)/i.test(r) ? 2 : /^(t|3)/i.test(r) ? 3 : 4);   // 0 = the last one
const RANKW = ['Last', 'First', 'Second', 'Third', 'Fourth'];

export function makeCore(C) {
  const { addDays, addMonths, dow, weekStart, daysInMonth, validDay, toMin, toHm, hmOk, clip } = C;
  const DEPT = C.DEPTS.map((d) => d[0]);
  const nthDow = (y, m, wd, n) => {   // the n-th (or last, n = 0) weekday of a month
    const last = daysInMonth(y, m), first = 1 + ((wd - dow(`${y}-${pad(m)}-01`) + 7) % 7);
    const d = n ? first + 7 * (n - 1) : first + 7 * Math.floor((last - first) / 7); return d <= last ? `${y}-${pad(m)}-${pad(d)}` : '';
  };
  const domNext = (d, today) => {     // the next "15th", today counts; a month without that day is skipped
    let [y, m] = today.split('-').map(Number);
    for (let i = 0; i < 4; i++) { if (d <= daysInMonth(y, m)) { const v = `${y}-${pad(m)}-${pad(d)}`; if (v >= today) return v; } m++; if (m > 12) { m = 1; y++; } }
    return '';
  };
  const monIdx = (w) => C.MON.findIndex((x) => x.toLowerCase() === w.slice(0, 3).toLowerCase()) + 1;
  const eom = (day) => { const [y, m] = day.split('-').map(Number); return `${y}-${pad(m)}-${pad(daysInMonth(y, m))}`; };
  const clock = (h, m, half) => {     // a spoken clock time without am / pm: 1 to 6 = afternoon, as parseQuick's "at 3"
    let H = Number(h); if (half === 'pm' && H < 12) H += 12; else if (half === 'am' && H === 12) H = 0; else if (!half && H >= 1 && H <= 6) H += 12;
    return H < 24 && m < 60 ? `${pad(H)}:${pad(m)}` : '';
  };

  /**
   * a sentence -> { kind, text, due, time, est, prio, tags, ctx, dept, recur, project, status, energy, checklist, note, who, remind, until, wide, guess }
   * o: { ms (now, for "in 20 min" across midnight and the clock change), status (an undated task), keep: [phrases that are part of the title], kind }
   * guess[field] = true when he did not say it outright (friday morning -> 9:00); the page draws those chips dashed.
   */
  function parse(input, today, nowMin, o) {
    o = o || {};
    const raw = String(input == null ? '' : input).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').trim().slice(0, LIMITS.sentence);
    const x = { kind: '', energy: '', checklist: [], note: '', who: '', remind: 0, until: '', wide: false, guess: {} };
    let due = '', time = '', est = null, prio = null, dept = '', recur = null, dom = 0;
    const held = [];
    const hold = (t) => { held.push(t); return `\uE000${held.length - 1}\uE001`; };
    let s = ` ${raw} `;
    /* "words in quotes" and what he tapped back into the title are never read as dates */
    for (const k of (o.keep || [])) { const at = k ? s.toLowerCase().indexOf(` ${k.toLowerCase()} `) : -1; if (at >= 0) s = s.slice(0, at + 1) + hold(s.slice(at + 1, at + 1 + k.length)) + s.slice(at + 1 + k.length); }
    s = s.replace(/ "([^"]{1,120})"(?=[ ,.!?])/g, (m, t) => ' ' + hold(`"${t}"`));
    const take = (re, fn) => { s = s.replace(re, (...m) => { const r = fn(...m); return r === false ? m[0] : typeof r === 'string' ? ` ${r} ` : ' '; }).replace(/ {2,}/g, ' '); if (!s.startsWith(' ')) s = ' ' + s; if (!s.endsWith(' ')) s += ' '; };

    /* what kind of entry, when he says it first */
    take(/^ (task|event|appointment|priority|goal|weekly goal|win|waiting)\s?: ?(?=\S)/i, (_, k) => { k = k.toLowerCase(); x.kind = k === 'appointment' ? 'event' : k === 'weekly goal' ? 'goal' : k; });
    take(/^ (?:i'?m |still )?waiting (?:on|for) /i, () => { x.kind = 'waiting'; });
    take(/^ (?:please |hey |ok )?(?:remind me|don't let me forget|remember|i (?:have|need) to|add(?: a)? task) (?:to )?(?=[^\s\d])/i, (m) => (/remember|have|need/.test(m) && !/ to $/.test(m) ? false : undefined));
    take(/ (?:\/\/|--) (.+) $/, (_, n) => { x.note = clip(unhold(n), 500); });

    /* dictated numbers: "three thirty pm", "at five", "twenty minutes", "p m" */
    take(/ p\.? ?m\.?(?= )/gi, () => 'pm'); take(/ a\.? m\.?(?= )/gi, () => 'am');
    take(new RegExp(` (at |by |from |to )?(${ONES}) (${TENS}|fifteen|ten|forty[ -]five)?(?: ?o'?clock)? ?(am|pm)(?= )`, 'gi'), (_, p, h, m, ap) => (N1[h.toLowerCase()] > 12 ? false : `${p || ''}${N1[h.toLowerCase()]}:${pad(m ? numOf(m) : 0)}${ap}`));
    take(new RegExp(` (at|by|from|to|until) (${ONES})(?: (thirty|fifteen|forty[ -]five))?(?: o'?clock)?(?= )`, 'gi'), (_, p, h, m) => { const H = N1[h.toLowerCase()]; if (H > 12) return false; return m ? `${p} ${clock(H, numOf(m))}` : `${p} ${H}`; });
    take(new RegExp(` (${NUMW}) (minutes?|mins?|hours?|hrs?|days?|weeks?|months?)(?= )`, 'gi'), (_, n, u) => `${numOf(n)} ${u}`);
    take(/ (\d{1,2})(?::(\d\d))? ?o'?clock(?= )/gi, (_, h, m) => `at ${m ? `${h}:${m}` : h}`); take(/ at at /g, () => 'at');
    take(/ (tomm?orr?ow|tommorow|tomorow|2moro|tmw|tmrow)(?= )/gi, () => 'tomorrow');
    take(/ hashtag ([a-z0-9_-]{2,24})(?= )/gi, (_, t) => '#' + t);

    /* from now: "in 20 min", "in an hour and a half" (a real moment, so midnight and the clock change come out right) */
    const inMin = (k) => {
      if (!(k > 0) || k > 60 * 72) return false;
      const base = o.ms != null ? o.ms : null;
      if (base != null) { const n = C.nowOf(new Date(base + k * 60000)); due = n.day; time = toHm(n.min); }
      else { const t = (nowMin || 0) + k; due = addDays(today, Math.floor(t / 1440)); time = toHm(t); }
    };
    take(/ in (?:an? )?half(?: an?)? hour(?= )/gi, () => inMin(30)); take(/ in (?:a )?quarter of an hour(?= )/gi, () => inMin(15));
    take(/ in an hour and a half(?= )/gi, () => inMin(90)); take(/ in (\d{1,2}) and a half hours(?= )/gi, (_, h) => inMin(Number(h) * 60 + 30));
    take(/ in (an?|\d{1,2}(?:\.\d{1,2})?) ?(?:h|hr|hrs|hours?)(?: (?:and )?(\d{1,2}) ?(?:m|mins?|minutes?))?(?: from now)?(?= )/gi, (_, h, m) => inMin(Math.round(numOf(h) * 60) + Number(m || 0)));
    take(/ in (an?|\d{1,3}) ?(?:m|mins?|minutes?)(?= )/gi, (_, m) => inMin(numOf(m)));
    take(/ (\d{1,3}) ?(?:mins?|minutes?) from now(?= )/gi, (_, m) => inMin(Number(m))); take(/ (an|\d{1,2}) ?(?:hours?|hrs?) from now(?= )/gi, (_, h) => inMin(numOf(h) * 60));

    /* a reminder before it starts (events carry one) */
    take(/ (?:and )?(?:with (?:a |an )?)?(?:remind(?:er)?(?: me)?|alert(?: me)?) (an?|\d{1,3}) ?(m|mins?|minutes?|h|hrs?|hours?|days?) (?:before|ahead|earlier)(?= )/gi, (_, n, u) => {
      const k = numOf(n) * (/^h/i.test(u) ? 60 : /^d/i.test(u) ? 1440 : 1); x.remind = C.REMINDS.map((r) => r[0]).filter(Boolean).reduce((a, b) => (Math.abs(b - k) < Math.abs(a - k) ? b : a));
    });

    /* repeats parseQuick does not know */
    take(new RegExp(` (?:on )?(?:the |every )?${RANK} (${DAYW}) of (?:every|each|the) month(?= )`, 'gi'), (m0, r, d) => {
      if (/the month/i.test(m0) || recur) return false; const n = rankOf(r), wd = FULL.indexOf(d.toLowerCase()); let [y, m] = today.split('-').map(Number), v = nthDow(y, m, wd, n); if (v < today) { m++; if (m > 12) { m = 1; y++; } v = nthDow(y, m, wd, n); } x.nth = [n, wd]; x.kind = x.kind || 'event'; due = v;
    });
    if (/ every /i.test(s)) take(/ (daily|weekly|monthly|yearly)(?= [a-z])/gi, (_, w) => hold(w));   // "weekly review every sunday": a name, the repeat stands behind it
    /* several weekdays in a row are a repeat; "jan 10 to jan 15" is one stretch of days */
    take(new RegExp(` (?:on )?((?:${DAYW}|${DAYS})(?:(?:, and |, | and | & | )(?:${DAYW}|${DAYS}))+)(?= )`, 'gi'), (m0, l, at0, all) => (/ every$/i.test(all.slice(0, at0)) ? '' : 'every ') + l.split(/, and |, | and | & | /).map(fullDay).join(' and '));   // also behind "every": "every mon wed fri" lost its Friday
    let stretch = '';
    take(new RegExp(` (?:from |on )?(${MONW}) (\\d{1,2})(?:st|nd|rd|th)? ?(?:-|–|to|through|thru|until) ?(?:(${MONW}) )?(\\d{1,2})(?:st|nd|rd|th)?(?= )(?! (?:am|pm|o'clock|minutes?|mins?|hours?) )`, 'gi'), (_, m1, d1, m2, d2) => {
      const A = C.parseQuick(`x ${m1} ${d1}`, today, null).due; if (!A) return false; const B = C.parseQuick(`x ${m2 || m1} ${d2}`, A, null).due; if (!B || B <= A || C.daysBetween(A, B) > 120) return false; due = A; stretch = B; recur = { f: 'day', n: 1 }; x.kind = x.kind || 'event';
    });
    take(/ (?:on )?(?:the )?(\d{1,2})(?:st|nd|rd|th) of (?:every|each) month(?= )/gi, (_, d) => { if (Number(d) < 1 || Number(d) > 31) return false; recur = { f: 'month', n: 1 }; dom = Number(d); });
    take(/ (?:every|each) (\d{1,2})(?:st|nd|rd|th)(?: of the month)?(?= )(?! (?:sun|mon|tue|wed|thu|fri|sat)[a-z]* )/gi, (_, d) => { if (Number(d) < 1 || Number(d) > 31) return false; recur = { f: 'month', n: 1 }; dom = Number(d); });
    take(/ (?:every month|each month|monthly) on the (\d{1,2})(?:st|nd|rd|th)?(?= )/gi, (_, d) => { if (Number(d) < 1 || Number(d) > 31) return false; recur = { f: 'month', n: 1 }; dom = Number(d); });
    take(new RegExp(` (?:every (?:other|2nd|second)|(?:every )?alternate) (${DAYW}|${DAYS})s?(?= )`, 'gi'), (_, d) => { recur = { f: 'week', n: 2, wd: [FULL.indexOf(fullDay(d))] }; });
    take(new RegExp(` (?:(?:every (?:two|2) weeks|biweekly|bi-weekly|fortnightly|every fortnight) on ((?:${DAYW}|${DAYS}))s?)(?= )`, 'gi'), (_, d) => { recur = { f: 'week', n: 2, wd: [FULL.indexOf(fullDay(d))] }; });
    take(/ (?:biweekly|bi-weekly|fortnightly|every fortnight)(?= )/gi, () => { recur = { f: 'week', n: 2, wd: [] }; });
    take(/ (?:every|each) (?:other|second|2nd) month(?= )/gi, () => { recur = { f: 'month', n: 2 }; });
    take(/ (?:(?:every|each) quarter(?= )|quarterly(?= $))/gi, () => { recur = { f: 'month', n: 3 }; });
    take(/ (?:annually|once a year)(?= )/gi, () => 'every year'); take(/ once a (day|week|month)(?= )/gi, (_, u) => 'every ' + u);
    take(new RegExp(` (?:every|each) (${MONW}) (\\d{1,2})(?:st|nd|rd|th)?(?= )`, 'gi'), (_, m, d) => `every year on ${m} ${d}`);
    take(/ (?:every|each) (morning|afternoon|evening|night)(?= )/gi, (_, p) => { recur = { f: 'day', n: 1 }; x.part = p.toLowerCase(); });
    take(new RegExp(` (?:every|each) (${DAYW}|${DAYS}) (morning|afternoon|evening|night)(?= )`, 'gi'), (_, d, p) => { x.part = p.toLowerCase(); return `every ${fullDay(d)}`; });
    take(/ (?:every|each) weekend(?= )/gi, () => { recur = { f: 'week', n: 1, wd: [0, 6] }; }); take(/ each (?=day|week|month|year|weekday)/gi, () => 'every');
    take(new RegExp(` each (?=(?:${DAYW}|${DAYS})(?: |,))`, 'gi'), () => 'every');
    take(new RegExp(` (?:on )?((?:${DAYW})s(?:(?:, | and |, and | & )(?:${DAYW})s)*)(?= )`, 'gi'), (_, l) => 'every ' + l.toLowerCase().replace(/&/g, 'and').replace(/days\b/g, 'day'));
    take(new RegExp(` every ((?:${DAYW}|${DAYS})(?:/(?:${DAYW}|${DAYS}))+)(?= )`, 'gi'), (_, l) => 'every ' + l.split('/').join(' and '));
    take(new RegExp(` every (${DAYW}|${DAYS}) (?:to|through|thru|-) (${DAYW}|${DAYS})(?= )`, 'gi'), (_, a, b) => { const p = FULL.indexOf(fullDay(a)), q = FULL.indexOf(fullDay(b)), wd = []; for (let k = p; ; k = (k + 1) % 7) { wd.push(k); if (k === q) break; } recur = { f: 'week', n: 1, wd }; });
    /* where a repeat ends (events have an end; tasks repeat until he stops them) */
    let ends = stretch;
    const isRep = () => !!recur || / (?:every|daily|weekly|monthly|yearly|weekdays) ?/i.test(s);
    take(new RegExp(` (?:until|till|through|ending) ((?:${MONW})(?: \\d{1,2}(?:st|nd|rd|th)?)?|(?:the )?end of (?:the )?(?:month|year)|\\d{1,2}/\\d{1,2}|20\\d\\d-\\d\\d-\\d\\d)(?= )`, 'gi'), (_, w) => {
      if (!isRep()) return false; w = w.toLowerCase();
      if (/end of/.test(w)) ends = /year/.test(w) ? `${today.slice(0, 4)}-12-31` : eom(today);
      else if (/^[a-z]+$/.test(w)) { const m = monIdx(w); let y = Number(today.slice(0, 4)); if (m < Number(today.slice(5, 7))) y++; ends = eom(`${y}-${pad(m)}-01`); }
      else ends = C.parseQuick('x ' + w, today, null).due;
      if (!validDay(ends)) { ends = ''; return false; }
    });
    let times = 0; take(/ for (?:the next )?(\d{1,2}) (weeks|months|days|times)(?= )/gi, (_, n, u) => { if (!isRep()) return false; times = Number(n); x.unit = u.toLowerCase(); });

    /* day words */
    take(/ (?:the )?day after tomorrow(?= )/gi, () => { due = addDays(today, 2); });
    take(new RegExp(` (?:a week from (today|tomorrow|${DAYW})|(${DAYW}) week)(?= )`, 'gi'), (_, a, b) => { const w = (a || b).toLowerCase(); due = w === 'today' ? addDays(today, 7) : w === 'tomorrow' ? addDays(today, 8) : addDays(today, (((FULL.indexOf(w) - dow(today) + 7) % 7) || 7) + 7); });
    take(new RegExp(` (?:the )?(${DAYW}) after next(?= )`, 'gi'), (_, d) => { due = addDays(addDays(weekStart(today), 14), (FULL.indexOf(d.toLowerCase()) + 6) % 7); });
    take(new RegExp(` (?:this )?coming (${DAYW}|${DAYS})(?= )`, 'gi'), (_, d) => 'on ' + fullDay(d));
    take(/ (?:on |by |at )?(?:the )?end of (?:the |this )?week(?= )/gi, () => 'eow'); take(/ (?:by )?(?:the )?end of (?:the |this )?day(?= )/gi, () => 'eod'); take(/ (?:by )?cob(?= )/gi, () => { due = today; time = time || '17:00'; });
    take(/ (?:on |by |at )?(?:(?:the )?end of (?:the |this )?month|eom|(?:the )?last day of (?:the|this) month)(?= )/gi, () => { due = eom(today); });
    take(/ (?:on |by |at )?(?:the )?end of next month(?= )/gi, () => { due = eom(addMonths(`${today.slice(0, 8)}01`, 1)); });
    take(/ (?:on |by |at )?(?:(?:the )?end of (?:the |this )?year|eoy)(?= )/gi, () => { due = `${today.slice(0, 4)}-12-31`; });
    take(/ next weekend(?= )/gi, () => { due = addDays(weekStart(today), 12); }); take(/ next year(?= )/gi, () => { due = `${Number(today.slice(0, 4)) + 1}-01-01`; });
    take(/ in (?:a fortnight|a couple of weeks)(?= )/gi, () => { due = addDays(today, 14); }); take(/ in a couple of days(?= )/gi, () => { due = addDays(today, 2); });
    take(/ (\d{1,3}|a) (days?|weeks?|months?) from (?:now|today)(?= )/gi, (_, n, u) => { const k = numOf(n); due = /^m/i.test(u) ? addMonths(today, k) : addDays(today, /^w/i.test(u) ? 7 * k : k); });
    take(/ in (\d{1,3}) (days?|weeks?|months?)(?= )/gi, (_, n, u) => { const k = Number(n); due = /^m/i.test(u) ? addMonths(today, k) : addDays(today, /^w/i.test(u) ? 7 * k : k); });
    take(new RegExp(` (?:on |by )?(?:the )?${RANK} (${DAYW}) (?:of|in) (?:(next month|this month|the month)|(${MONW}))(?= )`, 'gi'), (_, r, d, rel, mo) => {
      const n = rankOf(r); let [y, m] = today.split('-').map(Number);
      if (mo) { const k = monIdx(mo); if (k < m) y++; m = k; } else if (/next/i.test(rel)) { m++; if (m > 12) { m = 1; y++; } }
      let v = nthDow(y, m, FULL.indexOf(d.toLowerCase()), n); if (v < today && mo) v = nthDow(y + 1, m, FULL.indexOf(d.toLowerCase()), n); if (!v) return false; due = v;
    });
    take(new RegExp(` (?:on |by )?(${MONW})\\.? (\\d{1,2})(?:st|nd|rd|th)?,? (20\\d\\d)(?= )`, 'gi'), (_, m, d, y) => { const v = `${y}-${pad(monIdx(m))}-${pad(Number(d))}`; if (!validDay(v)) return false; due = v; });
    take(new RegExp(` (?:on |by )?(\\d{1,2})(?:st|nd|rd|th)? (?:of )?(${MONW})\\.?,? (20\\d\\d)(?= )`, 'gi'), (_, d, m, y) => { const v = `${y}-${pad(monIdx(m))}-${pad(Number(d))}`; if (!validDay(v)) return false; due = v; });
    take(/ (?:on |by )?(\d{1,2})\.(\d{1,2})\.(20\d\d)(?= )/g, (_, d, m, y) => { const v = `${y}-${pad(Number(m))}-${pad(Number(d))}`; if (!validDay(v)) return false; due = v; });
    take(/ (?:on|by|due) (?:the )?(\d{1,2})(?:st|nd|rd|th)(?! (?:of|floor|street|st|ave|avenue|grade|place))(?= )/gi, (_, d) => { const v = domNext(Number(d), today); if (!v) return false; if (/ (?:every month|monthly) /i.test(s)) { dom = Number(d); return; } due = v; });
    take(new RegExp(` (?:on|by|before) (${Object.keys(FIXED).sort((a, b) => b.length - a.length).join('|')})(?= )`, 'gi'), (_, w) => { const md = FIXED[w.toLowerCase()], y = Number(today.slice(0, 4)), v = `${y}-${md}`; due = v >= today ? v : `${y + 1}-${md}`; });
    /* a short weekday is a day when a time stands next to it or it ends the sentence ("call Joe fri 3pm"); "sat down" and "sun cream" stay words */
    const led = (all, i) => /(?:^| |,)(?:every|and|next|on|this|by|or|,)$/i.test(all.slice(0, i)) || /,$/.test(all.slice(0, i));   // parseQuick reads those itself
    take(new RegExp(` (${DAYS}),? (?=(?:at |by |from )?(?:\\d{1,2}(?::\\d\\d)?(?: ?(?:am|pm))|\\d{1,2}:\\d\\d|at \\d|noon|midnight|morning|afternoon|evening|night))`, 'gi'), (m0, d, at0, all) => (led(all, at0) ? false : 'on ' + fullDay(d)));
    take(new RegExp(` ((?:at )?\\d{1,2}(?::\\d\\d)? ?(?:am|pm)|\\d{1,2}:\\d\\d) (${DAYS})(?= )`, 'gi'), (_, t, d) => `${t} on ${fullDay(d)}`);
    take(/ (mon|tues?|wed|thu|thurs?|fri) $/i, (m0, d, at0, all) => (led(all, at0) ? false : 'on ' + fullDay(d)));

    /* clock words */
    take(/ (?:at )?half past (\d{1,2}|[a-z]+)(?::00)?(?: ?(am|pm))?(?= )/gi, (_, h, ap) => { const H = numOf(h); if (H < 1 || H > 12) return false; time = clock(H, 30, (ap || '').toLowerCase()); });
    take(/ (?:at )?(?:a )?quarter past (\d{1,2}|[a-z]+)(?::00)?(?: ?(am|pm))?(?= )/gi, (_, h, ap) => { const H = numOf(h); if (H < 1 || H > 12) return false; time = clock(H, 15, (ap || '').toLowerCase()); });
    take(/ (?:at )?(?:a )?quarter to (\d{1,2}|[a-z]+)(?::00)?(?: ?(am|pm))?(?= )/gi, (_, h, ap) => { const H = numOf(h); if (H < 1 || H > 12) return false; const t = clock(H, 0, (ap || '').toLowerCase()); time = toHm(toMin(t) - 15); });
    take(/ (?:at |by )?(\d{1,2})(?:[:.](\d\d))? (?:in the (morning|afternoon|evening)|at (night))(?= )/gi, (_, h, m, p, n) => { const H = Number(h); if (H > 23) return false; time = H > 12 ? `${pad(H)}:${pad(Number(m || 0))}` : clock(H === 12 && n ? 0 : H, Number(m || 0), H === 12 && n ? 'x' : /morning/i.test(p || '') ? 'am' : 'pm'); });
    take(/ (?:at |by )?(\d{1,2})\.(\d\d) ?(am|pm)(?= )/gi, (_, h, m, ap) => `${h}:${m}${ap}`);
    take(/ (at |by |from )?(\d{1,2}(?::\d\d)?)([ap])(?= )/gi, (_, p, h, ap) => `${p || ''}${h}${ap}m`);
    take(/ (?:at |by )(\d{1,2})(\d\d) ?(am|pm)?(?= )/gi, (_, h, m, ap) => { if (Number(h) > 23 || Number(m) > 59 || (ap && Number(h) > 12)) return false; if (ap) return `${h}:${m}${ap}`; time = String(h).length === 1 ? clock(Number(h), Number(m)) : `${pad(Number(h))}:${m}`; });
    take(/ at (1[3-9]|2[0-3])(?: ?h)?(?= )/gi, (_, h) => { time = `${h}:00`; });
    take(/ (?:at )?(\d{1,2})h(\d\d)(?= )/gi, (_, h, m) => { if (Number(h) < 7 || Number(h) > 23 || Number(m) > 59) return false; time = `${pad(Number(h))}:${m}`; });
    /* a range said in words, and one that runs past midnight */
    take(/(\d ?(?:am?|pm?)? ?(?:-|–|to|until|till) ?)(midnight|noon)(?= )/gi, (_, a, w) => `${a}${/mid/i.test(w) ? '12am' : '12pm'}`);
    const rng = (a, b) => { let k = toMin(b) - toMin(a); if (k <= 0) { k += 1440; if (k > 720) return false; } time = a; est = k; };
    const say = (h, m, ap) => (Number(h) > 23 || (ap && Number(h) > 12) ? '' : Number(h) > 12 || (m && !ap && String(h).length === 2) ? `${pad(Number(h))}:${pad(Number(m || 0))}` : clock(Number(h), Number(m || 0), (ap || '').toLowerCase()));
    take(/ (from|between) (\d{1,2})(?::(\d\d))? ?(am|pm)? ?(?:-|–|to|and|until|till) ?(\d{1,2})(?::(\d\d))? ?(am|pm)?(?= )/gi, (_, w, h1, m1, a1, h2, m2, a2) => {
      let A = say(h1, m1, a1 || (a2 && Number(h1) <= Number(h2) && Number(h1) !== 12 && Number(h2) !== 12 ? a2 : a2 && Number(h1) === 12 ? a2 : '')), B = say(h2, m2, a2 || (a1 && Number(h2) > Number(h1) && Number(h1) !== 12 ? a1 : ''));
      if (!hmOk(A) || !hmOk(B)) return false; return rng(A, B);
    });
    take(/ (\d{1,2})(?::(\d\d))? ?(am|pm) ?(?:-|–|to|until|till) ?(\d{1,2})(?::(\d\d))? ?(am|pm)(?= )/gi, (_, h1, m1, a1, h2, m2, a2) => { const A = say(h1, m1, a1), B = say(h2, m2, a2); if (!hmOk(A) || !hmOk(B) || toMin(B) > toMin(A)) return false; return rng(A, B); });

    /* part of the day: only beside a day word or after "in the" / "this" */
    const DW = `today|tomorrow|(?:on |next |this )?(?:${DAYW})`;
    take(new RegExp(` (${DW}) (morning|afternoon|evening|night|lunchtime)(?= )`, 'gi'), (_, d, p) => { x.part = p.toLowerCase(); return /^tomorrow$/i.test(d) ? 'tomorrow' : d; });
    take(/ this (morning|afternoon|evening)(?= )/gi, (_, p) => { x.part = p.toLowerCase(); due = due || today; });
    take(/ (?:first thing )?(?:in the (morning|afternoon|evening)|at (night|lunch|lunchtime)|(over lunch))(?= )/gi, (_, a, b, c) => { x.part = (a || b || (c && 'lunch')).toLowerCase(); });
    take(/ first thing(?= )/gi, () => { x.part = 'first'; });
    take(/ all day(?= )/gi, () => { x.allDay = true; x.kind = x.kind || 'event'; });

    /* "tonight at 9", "at 6 tomorrow morning": the part of the day settles an hour written without am or pm */
    const half = x.part === 'morning' || x.part === 'first' ? 'am' : ['afternoon', 'evening', 'night'].includes(x.part) || / tonight /i.test(s) ? 'pm' : '';
    if (half) { const mk = (_, h, m) => { const H = Number(h); return H < 1 || H > 11 ? false : `${H}:${m || '00'}${half}`; }; take(/ at (\d{1,2})(?::(\d\d))?(?= )(?! ?[ap]m)/gi, mk); take(/ (\d{1,2}):(\d\d)(?= )(?! ?[ap]m)/gi, mk); }

    /* lengths in words */
    take(/ (?:for )?(?:about |around |roughly )?half an hour(?= )/gi, () => { est = 30; }); take(/ (?:for )?an hour and a half(?= )/gi, () => { est = 90; });
    take(/ (?:for )?(\d{1,2}) and a half hours(?= )/gi, (_, h) => { est = Number(h) * 60 + 30; }); take(/ (?:for )(?:about |around )?an hour(?= )/gi, () => { est = 60; });
    take(/ (?:for |takes |about |~)(?:about |around |~)?(\d{1,3}) ?(?:m|mins?|minutes?)(?= )/gi, (_, m) => { est = Number(m); });
    take(/ (\d{1,2})h(\d\d?)(?:m)?(?= )/gi, (_, h, m) => { est = Number(h) * 60 + Number(m); }); take(/ (\d{1,3})-(?:min|minute)(?= )/gi, (_, m) => { est = Number(m); });
    take(/ (\d{1,2}) ?(?:hours?|hrs?|h) and (\d{1,2}) ?(?:minutes?|mins?|m)(?= )/gi, (_, h, m) => { est = Number(h) * 60 + Number(m); });

    /* how much it matters, energy, area */
    take(/ (?:\(?(?:urgent|high priority|top priority|very important)\)?!?)(?= $)/i, () => { prio = 1; }); take(/^ (?:urgent|important)\s?[:!-] ?(?=\S)/i, () => { prio = 1; });
    take(/ low priority(?= )/gi, () => { prio = 3; }); take(/ (?:asap|right away|as soon as possible)(?= )/gi, () => { prio = 1; if (!due) x.asap = true; });
    take(/ \(?(low|high|medium) (?:energy|focus)\)?(?= )/gi, (_, e) => { x.energy = e.toLowerCase() === 'medium' ? 'med' : e.toLowerCase(); });
    take(/ (?:area|category) (trading|mercury|business|money|work|personal|fitness)(?= )/gi, (_, d) => { dept = d.toLowerCase(); });

    /* parts of a task: "pack for the trip: passport, charger, tickets" */
    take(/ (\S*[^\s:]): ([^:]+) $/, (m0, c, l) => {
      if (x.kind && x.kind !== 'task') return false;
      const it = l.split(/\s*[,;]\s*|\s+and\s+(?=[^,;]*$)/).map((t) => t.trim()).filter(Boolean);
      if (it.length < 2 || !/[,;]/.test(l) || it.length > 20 || it.some((t) => t.length > 80)) return false;
      const last = tail(it[it.length - 1]); it[it.length - 1] = last[0]; if (!last[0]) it.pop();
      x.checklist = it.map((t) => clip(unhold(t), 120)).filter(Boolean); return c + ' ' + last[1];
    });
    function tail(t) {   // the last part may carry the date: "tickets tomorrow 5pm"
      const w = t.split(' '); for (let i = 1; i < w.length; i++) { const r = w.slice(i).join(' '), p = C.parseQuick('zz ' + r, today, nowMin, { status: 'inbox' }); if (p.text === 'zz' && (p.due || p.time || p.est || p.prio)) return [w.slice(0, i).join(' '), r]; }
      return [t, ''];
    }
    function unhold(t) { return String(t).replace(/\uE000(\d+)\uE001/g, (_, i) => held[Number(i)] || ''); }

    /* and now the words parseQuick knows */
    const loose = s.trim();
    const p = C.parseQuick(loose || raw, today, recur ? null : nowMin, { status: o.status != null ? o.status : 'inbox' });
    const r = { text: p.text, due: due || p.due, time: time || p.time, est: est != null ? est : p.est, prio: prio != null ? prio : p.prio, tags: p.tags, ctx: p.ctx, dept: dept || p.dept, recur: p.recur, project: p.project, status: p.status, ...x };
    if (recur) {
      const d = dom ? domNext(dom, today) : r.due && r.due !== today ? r.due : '';
      if (dom && Number(d.slice(8)) !== dom) r.recur = C.normRecur({ ...recur, dom });
      const base = due || (p.due && !p.recur && (p.due !== today || / today /i.test(` ${raw} `)) ? p.due : '') || d;
      const wd = recur.f === 'week' && !(recur.wd || []).length ? [dow(base || today)] : recur.wd;
      r.recur = C.normRecur({ ...recur, wd, dom: recur.f === 'month' ? dom || Number((base || today).slice(8)) : undefined });
      r.due = base || C.firstDue(r.recur, today);
    } else if (p.recur && dom) { r.recur = C.normRecur({ ...p.recur, dom }); r.due = domNext(dom, today); }
    else if (p.recur && due) { r.due = due; if (p.recur.f === 'month' || p.recur.f === 'year') r.recur = C.normRecur({ ...p.recur, dom: Number(due.slice(8)) }); }
    if (x.part && !r.time) { r.time = x.part === 'first' ? '' : PART[x.part]; if (x.part === 'first') r.time = o.wake && hmOk(o.wake) ? o.wake : '08:00'; r.guess.time = true; if (!r.due) r.due = nowMin != null && toMin(r.time) <= nowMin ? addDays(today, 1) : today; }
    if (x.asap && !r.due) { r.due = today; r.guess.due = true; }
    if (r.time && !r.due) r.due = nowMin != null && toMin(r.time) <= nowMin ? addDays(today, 1) : today;
    /* a repeat that starts "today" at a time already gone starts with its next one */
    if (recur && r.time && r.due === today && nowMin != null && toMin(r.time) <= nowMin && !/ today /i.test(` ${raw} `)) r.due = C.nextDue(r.recur, today);
    if (times && r.recur) { const k = x.unit === 'weeks' ? addDays(r.due, 7 * times - 1) : x.unit === 'months' ? addDays(addMonths(r.due, times), -1) : x.unit === 'days' ? addDays(r.due, times - 1) : null; if (k) ends = k; else { let d = r.due; for (let i = 1; i < times; i++) d = C.nextDue(r.recur, d); ends = d; } }
    if (ends && ends >= r.due) r.until = ends;
    if (r.due) r.status = r.status === 'someday' ? 'someday' : ''; if (r.due && r.status === 'someday') r.status = '';
    r.text = tidy(unhold(loose ? r.text : raw)) || clip(raw, C.MAX.text);
    /* "check in tomorrow": the little word belongs to the verb, not to the date */
    { const v = /\b(check|log|sign|clock|turn|hand|fill|move|drop|stop|swing) (in|by|on|for)\b/i.exec(raw); if (v && new RegExp(`\\b${v[1]}$`, 'i').test(r.text)) r.text += ' ' + v[2]; }
    if (x.kind === 'waiting') { const m = /^(.*?) from (.{2,60})$/i.exec(r.text), n = /^([\p{Lu}][\p{L}'.-]*(?: [\p{Lu}][\p{L}'.-]*){0,2}) (?:for|to send|to) (.+)$/u.exec(r.text); if (m) { r.text = m[1]; r.who = clip(m[2], 60); } else if (n) { r.who = clip(n[1], 60); r.text = n[2]; } }
    if (!r.kind) { r.kind = 'task'; if (r.due && r.time && (r.remind || r.until || EVENTISH.test(r.text))) { r.kind = 'event'; r.guess.kind = true; } else if (r.until) { r.kind = 'event'; r.guess.kind = true; } }
    if (o.kind) { r.kind = o.kind; delete r.guess.kind; }
    if (r.kind !== 'event') delete r.nth; if (stretch && r.kind !== 'event') r.recur = null;
    /* 3:15 with nothing beside it is read as the 24-hour clock says; the page asks whether he meant the afternoon */
    r.early = !!r.time && r.time >= '01:00' && r.time < '06:00' && time !== r.time && !/\d ?a\.?m?\b|morning|night/i.test(raw);
    delete r.part; delete r.unit; delete r.asap; delete r.allDay;
    return r;
  }
  /** for the page's smaller quick-add fields: the same fields as parseQuick, read by this reader when it is a plain task */
  function readLine(input, today, nowMin, o) {
    const p = parse(input, today, nowMin, o); if (p.kind !== 'task' && !p.guess.kind) return C.parseQuick(input, today, nowMin, o);
    const q = parse(input, today, nowMin, { ...(o || {}), kind: 'task' }); q.checklist = q.checklist.map((t) => ({ text: t })); delete q.kind; return q;
  }
  function tidy(t) {
    let s = clip(t, C.MAX.text); for (let k = 0; k < 3; k++) s = s.replace(/[\s,;:-]+$/, '').replace(/\s+(at|on|by|for|in|from|due|every|the|and)$/i, '').replace(/^(?:[,;:-]+\s*|(?:at|on|by|and)\s+)/i, '');
    return s;
  }

  /** what the parser would like to offer but he did not say: an area, a usual length. Never applied by itself. */
  function offers(p, tasks) {
    const out = {}; if (!p || !p.text) return out;
    if (!p.dept) { const a = AREA_WORDS.find(([id, re]) => DEPT.includes(id) && re.test(p.text)); if (a) out.dept = a[0]; }
    if (!p.est && (p.kind === 'task' || p.kind === 'event')) {
      const k = p.text.toLowerCase(), same = (tasks || []).filter((t) => t.text.toLowerCase() === k && (t.actual || t.est)).slice(-8).map((t) => t.actual || t.est).sort((a, b) => a - b);
      if (same.length) { out.est = same[Math.floor((same.length - 1) / 2)]; out.estN = same.length; }
    }
    return out;
  }
  const calFor = (p) => { const c = CAL_WORDS.find(([, re]) => re.test(p.text)); return c ? c[0] : { trading: 'trading', business: 'business', mercury: 'business', work: 'work', fitness: 'fitness' }[p.dept] || 'personal'; };

  /** the words behind a chip: the shortest phrase that, put back into the title, takes this field away and nothing else ('' when there is none) */
  function phraseOf(input, field, today, nowMin, o) {
    o = o || {}; const base = parse(input, today, nowMin, o), w = String(input).replace(/\s+/g, ' ').trim().split(' ');
    const has = (p) => (field === 'checklist' || field === 'tags' ? p[field].length : p[field]); if (!has(base)) return '';
    const rest = ['due', 'time', 'est', 'prio', 'recur', 'remind'].filter((f) => f !== field && !(field === 'due' && f === 'time') && !(field === 'recur' && f === 'due'));
    const fits = (i, n) => { const p = parse(input, today, nowMin, { ...o, keep: [...(o.keep || []), w.slice(i, i + n).join(' ')] }); return !has(p) && rest.every((f) => JSON.stringify(p[f]) === JSON.stringify(base[f])); };
    const left = new Set(base.text.toLowerCase().split(' ')), used = (i) => i >= 0 && i < w.length && !left.has(w[i].toLowerCase());
    for (let n = 1; n <= Math.min(7, w.length); n++) for (let i = 0; i + n <= w.length; i++) if (fits(i, n)) {
      let a = i, k = n; while (used(a + k) && fits(a, k + 1)) k++; while (used(a - 1) && fits(a - 1, k + 1)) { a--; k++; }   // "20" -> "20 min"
      return w.slice(a, a + k).join(' ');
    }
    return '';
  }

  /* ---------------------------------------------------------------- entries from an understood sentence */
  const taskOf = (p, ms) => C.makeTask({ text: p.text, due: p.due, time: p.time, est: p.est, prio: p.prio, tags: p.tags, ctx: p.ctx, dept: p.dept, recur: p.recur, project: p.project, goal: p.goal || '', status: p.status, energy: p.energy, note: p.note,
    checklist: (p.checklist || []).map((t) => (typeof t === 'string' ? { text: t } : t)) }, ms);
  /** one sentence as calendar events (a weekly repeat on several days = one event a day, the way the calendar stores them) */
  function eventsOf(p, today) {
    if (p.nth) { const out = []; let [y, m] = p.due.split('-').map(Number); for (let i = 0; i < LIMITS.spread; i++) { const v = nthDow(y, m, p.nth[1], p.nth[0]); if (v && (!p.until || v <= p.until)) out.push(...eventsOf({ ...p, nth: null, recur: null, until: '', due: v }, today)); m++; if (m > 12) { m = 1; y++; } } return out; }
    const day0 = p.due || today, r = p.recur, end = p.time && p.est ? toHm(p.est < 1440 ? toMin(p.time) + p.est : 1439) : p.time ? toHm(Math.min(1439, toMin(p.time) + 60)) : '';
    const mk = (day, repeat) => C.normEvent({ title: p.text, cal: p.cal || calFor(p), day, start: p.time, end, repeat, until: p.until, remind: p.remind, note: [p.note, ...(p.checklist || []).map((t) => '- ' + (t.text || t))].filter(Boolean).join('\n'), loc: p.loc });
    if (!r) return [mk(day0, 'none')].filter(Boolean);
    if (r.f === 'day' && r.n === 1) return [mk(day0, 'daily')].filter(Boolean);
    if (r.f === 'week' && r.n <= 2) {
      const wd = r.wd && r.wd.length ? r.wd : [dow(day0)]; if (r.n === 1 && wd.join() === '1,2,3,4,5') return [mk(C.firstDue(r, day0), 'weekdays')].filter(Boolean);
      return wd.map((d) => mk(addDays(day0, (d - dow(day0) + 7) % 7), r.n === 2 ? 'biweekly' : 'weekly')).filter(Boolean);
    }
    if (r.f === 'month' && r.n === 1) return [mk(day0, 'monthly')].filter(Boolean);
    if (r.f === 'year' && r.n === 1) return [mk(day0, 'yearly')].filter(Boolean);
    const out = []; let d = day0; for (let i = 0; i < LIMITS.spread && (!p.until || d <= p.until); i++) { const e = mk(d, 'none'); if (e) { e.until = ''; out.push(e); } d = C.nextDue(r, d); } return out;   // every 3 days, every quarter: the next 24 single days
  }
  /** what is already at that time, and the next free start that day: { with: title, free: 'HH:MM' } or null */
  function clash(p, st, tasks, today, nowMin) {
    if (!p.due || !p.time || (p.kind !== 'task' && p.kind !== 'event')) return null;
    const len = p.est || (p.kind === 'event' ? 60 : st.prefs.defEst || 30), s = toMin(p.time), e = s + len; let who = '';
    for (const v of C.expand(st.events, p.due, p.due)) if (!who && v.start && toMin(v.start) < e && (v.end ? toMin(v.end) : toMin(v.start) + 60) > s) who = v.title;
    for (const t of tasks) if (!who && !t.done && t.due === p.due && t.time && toMin(t.time) < e && toMin(t.time) + (t.est || st.prefs.defEst || 30) > s) who = t.text;
    for (const f of C.fixedOn(st.prefs.fixed, p.due)) if (!who && f.s < e && f.e > s) who = f.label;
    if (!who) return null;
    const W = C.dayWindow(st.prefs), from = p.due === today ? Math.max(W.wake, nowMin || 0) : W.wake, up = (m) => Math.ceil(m / 15) * 15;
    const slots = C.freeSlots(C.busyOn(p.due, st, tasks), from, W.sleep).map(([a, b]) => [up(a), b]).filter(([a, b]) => b - a >= len);
    const after = slots.find(([a, b]) => Math.max(a, up(s)) + len <= b), best = after ? Math.max(after[0], up(s)) : slots.length ? slots[slots.length - 1][0] : null;
    return { with: who, free: best != null ? toHm(best) : '' };
  }

  /* ---------------------------------------------------------------- a pasted list, or a template (the same thing: one sentence a line) */
  const isDayLine = (t, today) => { const p = parse(t, today, null, {}); return p.due && !p.time && !p.recur && clip(p.text, 200).toLowerCase() === clip(t, 200).toLowerCase() ? p.due : ''; };
  /** text -> { rows: [{ on, p, src, done, dup }], skipped, cut }. A line that is only a day ("Monday:") dates the lines under it; an indented line is a part of the line above. */
  function readList(text, today, nowMin, o) {
    o = o || {}; const src = String(text || '').slice(0, LIMITS.listChars).replace(/\r\n?/g, '\n'), cut = String(text || '').length > LIMITS.listChars;
    let lines = src.split('\n').map((l) => l.replace(/\t/g, '    ').replace(/[\u00a0\u2000-\u200b\ufeff]/g, ' ')).filter((l) => l.trim());
    if (lines.length === 1 && (lines[0].match(/[,;]/g) || []).length >= 2 && !/: /.test(lines[0])) lines = lines[0].split(/\s*[,;]\s*/).map((l) => l.replace(/^and /i, '')).filter(Boolean);
    const rows = [], seen = new Set((o.tasks || []).filter((t) => !t.done).map((t) => t.text.toLowerCase() + '|' + t.due)); let day = '', dept = '', skipped = 0, base = null;
    for (const l of lines) {
      if (rows.length >= LIMITS.lines) { skipped++; continue; }
      const ind = l.match(/^ */)[0].length, bullet = /^\s*(?:[-*•◦▪‣–]|\d{1,3}[.)]|[a-z][.)])\s+/i.test(l);
      let t = l.trim().replace(/^(?:[-*•◦▪‣–]\s+|\d{1,3}[.)]\s+|[a-z][.)]\s+)/i, ''), done = false;
      t = t.replace(/^\[( |x|X|✓|)\]\s*|^([☐☑✅✔□■])\s*/, (_, a, b) => { done = /[xX✓☑✅✔■]/.test(a || b || ''); return ''; });
      if (base == null) base = ind;
      const head = t.replace(/^#{1,4}\s+/, '').replace(/\s*:$/, ''), isHead = /^#{1,4}\s/.test(t) || /:$/.test(t);
      if (!t || /^[-=_*]{3,}$/.test(t)) continue;
      const dd = head.length < 30 && (isHead || !bullet) ? dayLine(head, today) : '';
      if (dd) { day = dd; base = null; continue; }
      if (isHead && !(ind > (base || 0) && rows.length)) { const k = head.toLowerCase(), f = C.DEPTS.find((d) => d[0] === k || d[1].toLowerCase() === k); dept = f ? f[0] : ''; base = null; if (!f && /^(someday|later|inbox|no date|anytime)$/i.test(head)) day = ''; continue; }
      if (ind > base && rows.length) { const last = rows[rows.length - 1].p; if (last.checklist.length < 40) last.checklist.push({ text: clip(t, 120), done }); continue; }
      const p = parse(t, today, nowMin, { ms: o.ms, wake: o.wake, status: o.status }); if (!clip(p.text, 200)) { skipped++; continue; }
      if (day) { if (!p.due) { p.due = day; p.status = ''; } else if (p.time && p.due !== day && !saysDay(t, today, nowMin)) p.due = day; }
      if (dept && !p.dept) p.dept = dept;
      const key = p.text.toLowerCase() + '|' + p.due, dup = seen.has(key); seen.add(key);
      rows.push({ on: !done && !dup, p, src: t, done, dup });
    }
    return { rows, skipped, cut };
  }
  const saysDay = (t, today, nowMin) => { const p = parse(t, today, nowMin, {}); return !!(p.recur || (p.due && p.due !== parse(t, addDays(today, 40), nowMin, {}).due && !p.time) || (p.time && parse(t.replace(/\b\d{1,2}(:\d\d)? ?(am|pm)?\b/gi, ' '), today, null, {}).due)); };
  function dayLine(t, today) {
    const w = t.trim(), wd = fullDay(w); if (wd && wd === FULL[dow(today)] && new RegExp(`^(?:${DAYW}|mon|tues?|wed|thu|thurs?|fri|sat|sun)$`, 'i').test(w)) return today;   // a list headed with today's own weekday is about today
    if (new RegExp(`^(?:${DAYW}|mon|tues?|wed|thu|thurs?|fri|sat|sun|today|tonight|tomorrow|this weekend|next week|next (?:${DAYW}))$`, 'i').test(w)) return C.parseQuick('x on ' + w.replace(new RegExp(`^(${DAYS})$`, 'i'), (d) => fullDay(d)).replace(/^(today|tonight|tomorrow|this|next)/i, (m) => m), today, null).due || C.parseQuick('x ' + w, today, null).due;
    const p = C.parseQuick('zz ' + w, today, null); return p.due && p.text === 'zz' && !p.time && !p.recur ? p.due : '';
  }

  /* ---------------------------------------------------------------- a calendar file in (.ics, RFC 5545). Untrusted: text only, bounded, nothing runs */
  const WDI = { SU: 0, MO: 1, TU: 2, WE: 3, TH: 4, FR: 5, SA: 6 };
  const WINTZ = { 'Eastern Standard Time': 'America/New_York', 'Central Standard Time': 'America/Chicago', 'Mountain Standard Time': 'America/Denver', 'Pacific Standard Time': 'America/Los_Angeles', 'GMT Standard Time': 'Europe/London', 'W. Europe Standard Time': 'Europe/Berlin', 'Romance Standard Time': 'Europe/Paris', 'Central Europe Standard Time': 'Europe/Budapest', 'GTB Standard Time': 'Europe/Athens', UTC: 'UTC' };
  const FMT = new Map();
  function fmtFor(tz) { if (!FMT.has(tz)) { let f = null; try { f = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }); } catch (e) { f = null; } FMT.set(tz, f); } return FMT.get(tz); }
  function wallIn(f, ms) { const o = {}; for (const p of f.formatToParts(new Date(ms))) o[p.type] = p.value; return Date.UTC(+o.year, +o.month - 1, +o.day, +o.hour, +o.minute); }
  /** a wall-clock time in a named zone -> a real moment (null when the zone is unknown) */
  function zoned(day, hm, tz) {
    const [y, m, d] = day.split('-').map(Number), w = Date.UTC(y, m - 1, d, Number(hm.slice(0, 2)), Number(hm.slice(3))); if (tz === 'UTC') return w;
    const f = fmtFor(WINTZ[tz] || tz); if (!f) return null; let t = w; for (let i = 0; i < 3; i++) t += w - wallIn(f, t); return t;
  }
  const unesc = (v) => String(v || '').replace(/\\([nN,;\\])/g, (_, c) => (/n/i.test(c) ? '\n' : c));
  const plain = (v) => unesc(v).replace(/<(?:br|\/p|\/div|\/li)[^>]{0,40}>/gi, '\n').replace(/<[^>]{0,400}>/g, '').replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
  function dateOf(v, par) {
    const m = /^(\d{4})(\d\d)(\d\d)(?:T(\d\d)(\d\d)(?:\d\d)?(Z)?)?$/.exec(String(v || '').trim()); if (!m) return null;
    const day = `${m[1]}-${m[2]}-${m[3]}`; if (!validDay(day)) return null; if (!m[4]) return { day, time: '', src: day };
    const hm = `${m[4]}:${m[5]}`; if (!hmOk(hm)) return null; const tz = m[6] ? 'UTC' : par && par.TZID ? par.TZID.replace(/^"|"$/g, '').replace(/^\/[^/]+\/[^/]+\//, '') : '';
    if (!tz) return { day, time: hm, src: day }; const ms = zoned(day, hm, tz); if (ms == null) return { day, time: hm, src: day, unknown: tz };
    const n = C.nowOf(new Date(ms)); return { day: n.day, time: toHm(n.min), src: day, ms };
  }
  function durMin(v) { const m = /^([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/.exec(String(v || '').trim()); if (!m) return null; const k = (+m[2] || 0) * 10080 + (+m[3] || 0) * 1440 + (+m[4] || 0) * 60 + (+m[5] || 0); return m[1] === '-' ? -k : k; }
  /** -> { ok, why, rows: [{ on, kind: 'event' | 'task', e | p, title, day, words, past, dup, note }], counts, cut }. Nothing is saved here. */
  function readIcs(text, today, o) {
    o = o || {}; const src = String(text || '');
    if (src.length > LIMITS.icsBytes) return { ok: false, why: `That file is too big (over ${Math.round(LIMITS.icsBytes / 1048576)} MB). Export a shorter time from your calendar.`, rows: [] };
    if (!/BEGIN:VCALENDAR/i.test(src.slice(0, 4000)) && !/BEGIN:VEVENT/i.test(src.slice(0, 4000))) return { ok: false, why: 'That is not a calendar file (.ics).', rows: [] };
    const lines = src.replace(/\r\n?/g, '\n').replace(/\n[ \t]/g, '').split('\n'), comps = []; let cur = null, sub = 0;
    for (const l of lines) {
      const b = /^BEGIN:(\w+)\s*$/i.exec(l), e = /^END:(\w+)\s*$/i.exec(l);
      if (b) { const k = b[1].toUpperCase(); if (cur) { sub++; if (k === 'VALARM') cur.inAlarm = true; } else if (k === 'VEVENT' || k === 'VTODO') cur = { k, f: {}, ex: [], alarm: null }; continue; }
      if (e) { if (cur) { if (sub) { sub--; cur.inAlarm = false; } else { comps.push(cur); cur = null; if (comps.length >= 5000) break; } } continue; }
      if (!cur || l.length > 20000) continue;
      const m = /^([A-Za-z-]+)((?:;[A-Za-z-]+=(?:"[^"]*"|[^;:]*))*):(.*)$/.exec(l); if (!m) continue;
      const name = m[1].toUpperCase(), par = {}; for (const q of m[2].match(/;[A-Za-z-]+=(?:"[^"]*"|[^;]*)/g) || []) { const i = q.indexOf('='); par[q.slice(1, i).toUpperCase()] = q.slice(i + 1); }
      if (cur.inAlarm) { if (name === 'TRIGGER' && cur.alarm == null) { const d = durMin(m[3]); if (d != null && d <= 0) cur.alarm = -d; } continue; }
      if (sub) continue; if (name === 'EXDATE') { for (const v of m[3].split(',').slice(0, 400)) { const d = dateOf(v, par); if (d) cur.ex.push(d.day); } } else if (!cur.f[name]) cur.f[name] = { v: m[3], par };
    }
    const have = new Set((o.events || []).map((e) => `${e.title.toLowerCase()}|${e.day}|${e.start}`)), haveT = new Set((o.tasks || []).map((t) => `${t.text.toLowerCase()}|${t.due}`));
    const moved = new Map(); for (const c of comps) if (c.f['RECURRENCE-ID'] && c.f.UID) { const d = dateOf(c.f['RECURRENCE-ID'].v, c.f['RECURRENCE-ID'].par); if (d) { if (!moved.has(c.f.UID.v)) moved.set(c.f.UID.v, []); moved.get(c.f.UID.v).push(d.day); } }
    const rows = []; let bad = 0, cancelled = 0, cut = 0; const zones = new Set();
    for (const c of comps) {
      const F = c.f, title = clip(plain(F.SUMMARY && F.SUMMARY.v), C.MAX.text) || (c.k === 'VEVENT' ? 'Busy' : '');
      if (F.STATUS && /CANCELLED/i.test(F.STATUS.v)) { cancelled++; continue; }
      if (c.k === 'VTODO') { if (!title) { bad++; continue; } if (F.COMPLETED || (F.STATUS && /COMPLETED/i.test(F.STATUS.v))) continue; const d = F.DUE ? dateOf(F.DUE.v, F.DUE.par) : null, p = { text: title, due: d ? d.day : '', time: d ? d.time : '', note: clipNote(plain(F.DESCRIPTION && F.DESCRIPTION.v)), status: d ? '' : 'inbox', prio: { 1: 1, 2: 1, 3: 2, 4: 2, 5: 3 }[F.PRIORITY && F.PRIORITY.v] || 0 }; const dup = haveT.has(`${title.toLowerCase()}|${p.due}`); rows.push({ kind: 'task', p, title, day: p.due, start: p.time, words: '', past: !!p.due && p.due < today, dup, on: !dup, note: '' }); continue; }
      const a = F.DTSTART && dateOf(F.DTSTART.v, F.DTSTART.par); if (!a) { bad++; continue; } if (a.unknown) zones.add(a.unknown);
      let b = F.DTEND && dateOf(F.DTEND.v, F.DTEND.par); const dur = !b && F.DURATION ? durMin(F.DURATION.v) : null;
      const why = []; let start = a.time, end = '', until = '', repeat = 'none', days = [a.day];
      if (!b && dur > 0) { if (start) { const t = toMin(start) + dur; b = { day: addDays(a.day, Math.floor(t / 1440)), time: toHm(t) }; } else b = { day: addDays(a.day, Math.max(1, Math.round(dur / 1440))), time: '' }; }
      if (start && b && b.time) { if (b.day === a.day && b.time > start) end = b.time; else if (b.day === addDays(a.day, 1) && b.time < start) end = b.time; else if (b.day > a.day) { end = '23:59'; if (start === '23:59') end = ''; why.push(`ends ${C.dayShort(b.day)} ${C.fmtTime(b.time)}: shown until midnight`); } }
      const span = !start && b && b.day > addDays(a.day, 1) ? addDays(b.day, -1) : '';   // an all-day event over several days (the end day is not included)
      if (F.RRULE) {
        const R = {}; for (const q of F.RRULE.v.split(';')) { const [k, v] = q.split('='); if (v) R[k.toUpperCase()] = v.toUpperCase(); }
        const n = Math.max(1, Number(R.INTERVAL) || 1), by = (R.BYDAY || '').split(',').filter(Boolean), simple = by.every((d) => WDI[d] != null), shift = Math.max(-1, Math.min(1, C.daysBetween(a.src, a.day)));
        const wds = [...new Set(by.filter((d) => WDI[d] != null).map((d) => (WDI[d] + shift + 7) % 7))].sort(); let rec = null;
        if (R.FREQ === 'DAILY' && !by.length) rec = { f: 'day', n }; else if ((R.FREQ === 'WEEKLY' || (R.FREQ === 'DAILY' && n === 1)) && simple) rec = { f: 'week', n, wd: wds.length ? wds : [dow(a.day)] };
        else if (R.FREQ === 'MONTHLY' && !by.length && !R.BYSETPOS && (!R.BYMONTHDAY || Number(R.BYMONTHDAY) === Number(a.src.slice(8)))) rec = { f: 'month', n, dom: Number(a.day.slice(8)) }; else if (R.FREQ === 'YEARLY' && !by.length && !R.BYSETPOS) rec = { f: 'year', n, dom: Number(a.day.slice(8)) };
        else if (R.FREQ === 'MONTHLY' && by.length === 1 && /^-?\d?[A-Z]{2}$/.test(by[0])) rec = { nth: [Number(by[0].slice(0, -2)) || Number(R.BYSETPOS) || 1, WDI[by[0].slice(-2)]], n };
        const u = R.UNTIL ? dateOf(R.UNTIL, {}) : null; if (u) until = u.day; const cnt = Math.min(1000, Number(R.COUNT) || 0);
        const next = (d) => { if (rec.nth) { let [y, m] = d.split('-').map(Number); for (let i = 0; i < 24; i++) { m += rec.n; while (m > 12) { m -= 12; y++; } const v = nthDow(y, m, rec.nth[1], rec.nth[0] < 0 ? 0 : rec.nth[0]); if (v) return v; } return ''; } return C.nextDue(rec, d); };
        if (!rec) why.push('its repeat is unusual: only the first day is taken');
        else if (span) why.push('repeats, several days long: only the first one is taken');
        else {
          if (cnt) { let d = a.day; for (let i = 1; i < cnt; i++) d = next(d); if (!until || d < until) until = d; }
          const w = rec.wd || [];
          if (rec.f === 'day' && n === 1) repeat = 'daily'; else if (rec.f === 'week' && n === 1 && w.join() === '1,2,3,4,5' && w.includes(dow(a.day))) repeat = 'weekdays';
          else if (rec.f === 'week' && n <= 2) { repeat = n === 2 ? 'biweekly' : 'weekly'; days = w.map((d) => { const k = (d - dow(a.day) + 7) % 7, v = addDays(a.day, k); return n === 2 && C.weekStart(v) !== C.weekStart(a.day) ? addDays(v, 7) : v; }).sort(); }
          else if (rec.f === 'month' && n === 1 && Number(a.day.slice(8)) <= 28) repeat = 'monthly'; else if (rec.f === 'year' && n === 1) repeat = 'yearly';
          else {   // every 3 weeks, the second Tuesday, the 31st: the coming ones as single days
            days = []; let d = a.day; for (let i = 0; i < 3000 && d && days.length < LIMITS.spread && (!until || d <= until); i++) { if (d >= today) days.push(d); d = next(d); }
            until = ''; if (!days.length) { days = [a.day]; } else why.push(`${rec.nth ? `The ${rec.nth[0] < 0 ? 'last' : ['', 'first', 'second', 'third', 'fourth', 'fifth'][rec.nth[0]] || ''} ${C.WDL[rec.nth[1]]} of a month` : C.recurWords(rec)}: the next ${days.length} are added one by one`);
          }
        }
      }
      if (span) { repeat = 'daily'; until = span; }
      const ex = [...c.ex, ...(F['RECURRENCE-ID'] ? [] : moved.get(F.UID && F.UID.v) || [])]; days = days.filter((d) => repeat !== 'none' || !ex.includes(d) || days.length === 1);
      const link = F.URL && /^https?:\/\//i.test(F.URL.v) ? F.URL.v : '', cal = calFor({ text: title, dept: '' });
      if (rows.length >= LIMITS.icsRows) { cut++; continue; }
      const mk = (day) => C.normEvent({ title, cal, day, start, end, repeat: until && until <= day ? 'none' : repeat, until, ex, remind: c.alarm > 0 ? nearRemind(c.alarm) : 0, loc: clip(plain(F.LOCATION && F.LOCATION.v), 120), note: clipNote([plain(F.DESCRIPTION && F.DESCRIPTION.v), link].filter(Boolean).join('\n')) });
      const all = days.map(mk).filter((e) => e && !(until && e.day > until)); if (!all.length) { bad++; continue; }   // one row a series, however many entries it needs
      const e = all[0], fin = all[all.length - 1], last = fin.repeat === 'none' ? fin.day : fin.until, past = !!last && last < today, dup = all.every((v) => have.has(`${title.toLowerCase()}|${v.day}|${start}`));
      const rep = span ? `until ${C.dayShort(span)}` : e.repeat === 'none' ? '' : (all.length > 1 ? C.recurWords({ f: 'week', n: repeat === 'biweekly' ? 2 : 1, wd: all.map((v) => dow(v.day)).sort() }) : (C.REPEATS.find((q) => q[0] === e.repeat) || [, ''])[1]) + (e.until ? ` until ${C.dayShort(e.until)}` : '');
      rows.push({ kind: 'event', e, all, title, day: e.day, start, words: rep, past, dup, on: !past && !dup, note: why.join('; ') });
    }
    rows.sort((p, q) => (p.past - q.past) || (p.day || '9').localeCompare(q.day || '9') || (p.start || '').localeCompare(q.start || ''));
    if (!rows.length) return { ok: false, why: comps.length ? 'No event in that file could be read.' : 'That calendar file is empty.', rows: [], bad, cancelled };
    return { ok: true, why: '', rows, bad, cancelled, cut, zones: [...zones] };
  }
  const nearRemind = (k) => C.REMINDS.map((r) => r[0]).filter(Boolean).reduce((a, b) => (Math.abs(b - k) < Math.abs(a - k) ? b : a));
  const clipNote = (v) => String(v || '').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '').replace(/\n{3,}/g, '\n\n').trim().slice(0, 1000);

  /* ---------------------------------------------------------------- a calendar file out: his own events and dated tasks, never the bots or the news */
  const US = { 'America/New_York': [-300, 'EST', 'EDT'], 'America/Detroit': [-300, 'EST', 'EDT'], 'America/Toronto': [-300, 'EST', 'EDT'], 'America/Chicago': [-360, 'CST', 'CDT'], 'America/Denver': [-420, 'MST', 'MDT'], 'America/Los_Angeles': [-480, 'PST', 'PDT'] };
  const esc = (v) => String(v || '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/([,;])/g, '\\$1');
  function fold(l) { const out = []; let cur = '', n = 0; for (const ch of l) { const k = ch.codePointAt(0), b = k < 128 ? 1 : k < 2048 ? 2 : k < 65536 ? 3 : 4; if (n + b > 74) { out.push(cur); cur = ' '; n = 1; } cur += ch; n += b; } out.push(cur); return out.join('\r\n'); }
  /** o: { from, to ('' = no end), tasks: bool, tz, ms } -> { text, events, tasks } */
  function writeIcs(st, tasks, o) {
    const tz = US[o.tz] ? o.tz : '', D = (d) => d.replace(/-/g, ''), stamp = new Date(o.ms).toISOString().replace(/[-:]|\.\d{3}/g, ''), at = (d, t) => `${D(d)}T${t.replace(':', '')}00`, P = tz ? `;TZID=${tz}` : '';
    const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Olympus//Planner//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:Planner']; let ne = 0, nt = 0;
    if (tz) { const [off, a, b] = US[tz], z = (m) => `-${pad(Math.floor(-m / 60))}${pad(-m % 60)}`; L.push('X-WR-TIMEZONE:' + tz, 'BEGIN:VTIMEZONE', 'TZID:' + tz, 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:' + z(off), 'TZOFFSETTO:' + z(off + 60), 'TZNAME:' + b, 'DTSTART:20070311T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU', 'END:DAYLIGHT', 'BEGIN:STANDARD', 'TZOFFSETFROM:' + z(off + 60), 'TZOFFSETTO:' + z(off), 'TZNAME:' + a, 'DTSTART:20071104T020000', 'RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU', 'END:STANDARD', 'END:VTIMEZONE'); }
    const RR = { daily: 'FREQ=DAILY', weekdays: 'FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR', weekly: 'FREQ=WEEKLY', biweekly: 'FREQ=WEEKLY;INTERVAL=2', monthly: 'FREQ=MONTHLY', yearly: 'FREQ=YEARLY' }, WK = Object.keys(WDI);
    const put = (id, title, day, start, end, x) => {
      L.push('BEGIN:VEVENT', `UID:${id}@olympus-planner`, 'DTSTAMP:' + stamp, 'SUMMARY:' + esc(title));
      if (start) { L.push(`DTSTART${P}:${at(day, start)}`); if (end) L.push(`DTEND${P}:${end <= start ? at(addDays(day, 1), end) : at(day, end)}`); } else L.push('DTSTART;VALUE=DATE:' + D(day), 'DTEND;VALUE=DATE:' + D(addDays(day, 1)));
      if (x.rr) L.push('RRULE:' + x.rr); for (const d of x.ex || []) L.push(start ? `EXDATE${P}:${at(d, start)}` : 'EXDATE;VALUE=DATE:' + D(d)); if (x.loc) L.push('LOCATION:' + esc(x.loc)); if (x.note) L.push('DESCRIPTION:' + esc(x.note));
      if (x.free) L.push('TRANSP:TRANSPARENT'); if (x.remind != null) L.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc(title), `TRIGGER:-PT${x.remind}M`, 'END:VALARM'); L.push('END:VEVENT');
    };
    const until = (u, start) => (!u ? '' : ';UNTIL=' + (start ? (tz ? new Date(zoned(u, '23:59', tz)).toISOString().replace(/[-:]|\.\d{3}/g, '') : D(u) + 'T235900') : D(u)));
    for (const e of st.events) {
      const last = e.repeat === 'none' ? e.day : e.until; if ((last && last < o.from) || (o.to && e.day > o.to)) continue; let first = e.day;
      while (e.repeat === 'weekdays' && !C.occursOn({ ...e, ex: [] }, first)) first = addDays(first, 1);
      put(e.id, e.title, first, e.start, e.end || (e.start ? toHm(Math.min(1439, toMin(e.start) + 60)) : ''), { rr: RR[e.repeat] ? RR[e.repeat] + until(o.to && (!e.until || o.to < e.until) ? o.to : e.until, e.start) : '', ex: e.repeat === 'none' ? [] : e.ex, loc: e.loc, note: e.note, remind: e.remind > 0 && e.start ? e.remind : null }); ne++;
    }
    if (o.tasks) for (const t of tasks) {
      if (t.done || !t.due || t.due < o.from || (o.to && t.due > o.to)) continue; const r = t.recur, dayRR = r && { day: 'DAILY', week: 'WEEKLY', month: 'MONTHLY', year: 'YEARLY' }[r.f];
      const start = t.time || (t.block && t.block.day === t.due ? t.block.start : ''); let first = t.due; if (r && r.f === 'week' && r.wd.length && !r.wd.includes(dow(first))) first = C.firstDue(r, first);
      put(t.id, t.text, first, start, start ? toHm(toMin(start) + (t.est || st.prefs.defEst || 30)) : '', { rr: dayRR ? `FREQ=${dayRR}${r.n > 1 ? `;INTERVAL=${r.n}` : ''}${r.f === 'week' && r.wd.length ? ';BYDAY=' + r.wd.map((d) => WK[d]).join(',') : ''}${o.to ? until(o.to, start) : ''}` : '', note: [t.note, ...t.checklist.map((c) => `${c.done ? '[x]' : '[ ]'} ${c.text}`)].filter(Boolean).join('\n'), remind: start ? 0 : null, free: !start }); nt++;
    }
    L.push('END:VCALENDAR'); return { text: L.map(fold).join('\r\n') + '\r\n', events: ne, tasks: nt };
  }

  /* ---------------------------------------------------------------- templates: a name + one sentence a line, dated from the day he picks */
  const STARTERS = [
    { id: 's-week', name: 'Weekly reset', lines: 'Clear the inbox 15 min\nLook back at last week 20 min\nPick three priorities 10 min\nPlan the next seven days 20 min' },
    { id: 's-client', name: 'New website client', lines: 'Kickoff call 30 min\nCollect logo, photos and texts tomorrow 20 min\nFirst draft of the homepage in 3 days 2h !1\nSend the draft for feedback in 4 days 15 min\nLaunch and send the invoice in 10 days 45 min !1' },
    { id: 's-trip', name: 'Trip', lines: 'Pack 45 min: passport, charger, toothbrush, medicine\nCheck in for the flight 10 min\nCharge headphones and power bank\nEmpty the fridge 10 min' },
  ];
  function normTemplates(l) { return (Array.isArray(l) ? l : []).filter((t) => t && clip(t.name, 60) && typeof t.lines === 'string' && t.lines.trim()).slice(0, LIMITS.templates).map((t, i) => ({ id: String(t.id || 'tp' + i).replace(/[^\w-]/g, '').slice(0, 40), name: clip(t.name, 60), lines: t.lines.replace(/\r/g, '').slice(0, 6000), used: Number(t.used) || 0 })); }
  /** the open tasks of a day as template lines ("save this day as a template") */
  function linesOfDay(tasks, day) { return tasks.filter((t) => !t.done && t.due === day).sort(C.sortTasks).map((t) => [t.text, t.time ? C.fmtTime(t.time).replace(' ', '').toLowerCase() : '', t.est ? `${t.est} min` : '', t.prio ? '!' + t.prio : '', ...t.tags.map((g) => '#' + g)].filter(Boolean).join(' ')).join('\n'); }

  /** several things said in one breath ("call mom at 3, then buy milk, then pay rent friday") -> one line each; [] when it is one thing */
  function splitSaid(input) {
    const q = String(input || '').replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').trim(); if (q.length < 12 || /"/.test(q)) return [];
    const l = q.replace(/(\S*[a-z0-9]{2})[.!?] +(?=[A-Z])/g, (m, w) => (/^(?:mrs?|ms|dr|st|vs|etc|inc|no|prof)$/i.test(w) ? m : w + '\n')).replace(/ *; */g, '\n').replace(/,? (?:and )?(?:then|after that|also) (?=\S)/gi, '\n').split('\n').map((t) => tidy(t.replace(/^(?:and|then|also) /i, ''))).filter(Boolean);
    return l.length > 1 && l.length <= 30 && l.every((t) => /\s/.test(t)) ? l : [];
  }
  const nthWords = (n) => `${RANKW[n[0]]} ${C.WD[n[1]]} of the month`;
  return { parse, splitSaid, readLine, nthWords, offers, calFor, phraseOf, taskOf, eventsOf, clash, readList, readIcs, writeIcs, STARTERS, normTemplates, linesOfDay, LIMITS, KINDS };
}
