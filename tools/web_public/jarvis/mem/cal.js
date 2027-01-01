// "What is on my calendar today?": his own Planner, the Google events this device has read, and what the engine reads from a calendar on his Mac.
// It says plainly when no calendar is connected: a list of tasks is not an answer to that question, and "nothing" is only true of what can be read here.
//   const C = createCal({ storage?, now?, run? });   await C.hear(text) -> { intent: 'k_cal', text, say, links } | null = not that question
// Reads only. Tests: tests/test_p0101_memory_cal.mjs
import { addDays, dow, WDL, clockOf, dayWord, localDay, and, n1 } from '../notice.js?v=3';
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1), low = (s) => String(s || '').toLowerCase().trim();
const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MAX = 6;
// another kind of calendar, or something to do with his own: not a question about his day
const OTHER = /\b(?:economic|earnings|news|market|trading|fed|content|post(?:ing)?|tax|moon|lunar|school|nba|nfl|payout|advent|mayan|gregorian|year|leap|invent\w*|page|app|button|panel|file)\b|\b(?:add|put|move|cancel|delete|remove|create|make|set|book|schedule|block|open|close|sync|import|export|write|clear)\b/;
const ASK = /^(?:(?:ok|okay|hey|so|and|jarvis|please|now|also)[, ]+)*(?:(?:can|could) you )?(?:what(?:'?s| is| are| do| does| did)?\b|do i\b|have i\b|did i\b|is there\b|are there\b|am i\b|any(?:thing)?\b|check\b|read\b|tell me\b|look at\b|how(?:'?s| is| does)\b|when(?:'?s| is| are)\b|who\b|which\b|my calendar\b|calendar\b)/;
const MINE = /\b(?:my|the) (?:calendar|calender|agenda)\b|^(?:calendar|calender)(?: (?:today|tomorrow))?$|\b(?:appointments?|meetings?)\b/;
const LINKED = /\bis (?:my |the |a |any )?(?:google |apple |phone )?calendar (?:connected|linked|synced|hooked up|working)\b|\b(?:can|do) you (?:see|read|have|know|access) (?:my |the )?(?:google |apple |phone )?calendar\b/;

/** the days a question is about -> { from, to, name } (today when it names none); null = a day I cannot read, so somebody else may */
export function span(t, today) {
  const one = (d, name) => ({ from: d, to: d, name: name || '' }), w = dow(today), sun = addDays(today, (7 - w) % 7); let m;
  if (/\bday after tomorrow\b/.test(t)) return one(addDays(today, 2)); if (/\b(?:tomorrow|tmrw?|tmr)\b/.test(t)) return one(addDays(today, 1)); if (/\b(?:today|tonight|this (?:morning|afternoon|evening)|right now)\b/.test(t)) return one(today);
  if (/\b(?:yesterday|last (?:week|month|night|\w+day))\b/.test(t)) return null;
  if (/\bnext week\b/.test(t)) return { from: addDays(sun, 1), to: addDays(sun, 7), name: 'next week' }; if (/\bweekend\b/.test(t)) return { from: w === 0 ? today : addDays(sun, -1) < today ? today : addDays(sun, -1), to: sun, name: 'this weekend' };
  if (/\b(?:this|the|my) week\b|\bnext (?:7|seven|few|couple(?: of)?) days\b/.test(t)) return { from: today, to: addDays(today, 6), name: 'the next 7 days' }; if (/\b(?:this|next) month\b|\bnext 30 days\b/.test(t)) return { from: today, to: addDays(today, 30), name: 'the next 30 days' };
  if ((m = /\b(sun|mon|tues|wednes|thurs|fri|satur)day\b/.exec(t))) { const k = (DAYS.indexOf(m[0]) - w + 7) % 7 || 7; return one(addDays(today, /\bnext (?:\w+day)\b/.test(t) && k < 7 && w !== 0 && DAYS.indexOf(m[0]) > w ? k + 7 : k)); }
  const mk = (mo, d) => { if (!(mo >= 0) || d < 1 || d > 31) return null; for (const y of [+today.slice(0, 4), +today.slice(0, 4) + 1]) { const s = `${y}-${String(mo + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`; if (s >= today && !isNaN(Date.parse(s))) return one(s); } return null; };
  if ((m = /\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?\b/.exec(t))) return mk(MON.indexOf(m[1]), +m[2]); if ((m = /\b(\d{1,2})\/(\d{1,2})\b/.exec(t))) return mk(+m[1] - 1, +m[2]);
  if ((m = /\bthe (\d{1,2})(?:st|nd|rd|th)\b/.exec(t))) { const mo = +today.slice(5, 7) - 1; return mk(+m[1] >= +today.slice(8) ? mo : (mo + 1) % 12, +m[1]); }
  return one(today);
}
/** is this a question about his calendar? -> 'linked' | 'next' | 'days' | '' */
export function ofCal(t0) {
  const t = low(t0).replace(/’/g, "'").replace(/[?.!,]+$/, ''); if (!t || t.length > 90) return ''; if (LINKED.test(t)) return 'linked'; if (!MINE.test(t) || !ASK.test(t) || OTHER.test(t)) return '';
  if (/\bwhat (?:is|are) (?:a|an) |\b(?:how (?:do|to|long|many people)|why|about what|notes?|minutes|prepare|prep|with (?:me|him|her|them) about)\b/.test(t)) return ''; return /\b(?:next|upcoming) (?:appointment|meeting)\b/.test(t) ? 'next' : 'days';
}
/** "when is dinner with sam", "what time is the dentist" -> the words that name it, or null */
const FILL = new Set(['the', 'a', 'an', 'my', 'our', 'with', 'for', 'at', 'on', 'to', 'of', 'and', 'next', 'again', 'appointment', 'meeting', 'event', 'thing', 'is', 'today', 'tomorrow']), FEAST = /\b(?:christmas|easter|thanksgiving|halloween|new year'?s?|valentine'?s?|ramadan|hanukkah|mother'?s day|father'?s day|super bowl|world cup|election)\b/;
const wordsOf = (s) => low(s).replace(/[^a-z0-9\u00c0-\u024f' ]+/g, ' ').split(/\s+/).filter((w) => w && !FILL.has(w));
export function named(t0) { const t = low(t0).replace(/’/g, "'").replace(/[?.!,]+$/, ''), m = /^(?:(?:ok|hey|so|and|jarvis)[, ]+)*(?:when(?:'?s| is| do i have)|what (?:time|day)(?:'?s| is| do i have)) (.{3,50})$/.exec(t); if (!m || FEAST.test(t)) return null; const w = wordsOf(m[1]); return w.length && w.length < 6 ? w : null; }
/** the title he means: every word he said is in it, and it does not hold much more */
const fits = (w, title) => { const T = wordsOf(title); return T.length > 0 && T.length <= w.length + 2 && w.every((x) => T.some((y) => y === x || (x.length > 3 && (y.startsWith(x) || x.startsWith(y) && y.length > 3)))); };
export function createCal(o0) {
  const o = obj(o0), nowMs = () => (typeof o.now === 'function' ? +o.now() : Date.now()), store = () => { if (o.storage) return o.storage; try { return localStorage; } catch (_) { return null; } }, rd = (k) => { try { return JSON.parse(store().getItem(k) || 'null'); } catch (_) { return null; } };
  const hm = (d) => `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`, min = (s) => { const m = /^(\d\d?):(\d\d)/.exec(s || ''); return m ? +m[1] * 60 + +m[2] : null; }; let told = '', none = 0;
  /** everything between two days: { E: [{ day, start, title, where }], T: tasks due, google: when it was read (ms) or 0 } */
  async function read(a, b) {
    const P = await import('../../renaissance/plancore.js?v=7'), E = [], T = P.normTasks(rd(P.TASKS_KEY)).filter((x) => !x.done && x.due && x.due >= a && x.due <= b);
    for (const e of P.expand(P.normState(rd(P.KEY)).events, a, b)) if (!e.cont) E.push({ day: e.occ, start: e.start || '', title: e.title, work: e.cal === 'work' });
    const G = obj(rd('ren.personal.google.events')); for (const e of arr(G.events)) { if (!e || typeof e.t !== 'string' || typeof e.s !== 'string') continue; const s = new Date(e.s), day = e.ad ? e.s.slice(0, 10) : isNaN(s) ? '' : localDay(+s); if (day >= a && day <= b) E.push({ day, start: e.ad ? '' : hm(s), title: e.t }); }
    return { E, T, google: +G.at > 0 ? +G.at : 0 };
  }
  /** the engine may read a calendar on his Mac: true / false = it does / it does not, null = it did not answer in time */
  async function engine(days, E) {
    if (typeof o.run !== 'function' || nowMs() - none < 6e5) return false; const ask = async (day) => { try { const r = await o.run('day_look', { day }); return r && typeof r.say === 'string' ? r : null; } catch (_) { return null; } }, slow = new Promise((ok) => setTimeout(() => ok(null), o.wait || 4000));
    const r = await Promise.race([ask(days[0]), slow]); if (!r) return null; if (/No calendar is read here/.test(r.say)) { none = nowMs(); return false; }
    const L = [r, ...(await Promise.race([Promise.all(days.slice(1, 8).map(ask)), slow]) || [])]; for (const x of L) for (const e of arr(x && x.items)) if (e && e.at && e.title) { const d = new Date(e.at * 1000); E.push({ day: e.day ? x.day : localDay(+d), start: e.day ? '' : hm(d), title: String(e.title) }); } return true;
  }
  const one = (e) => `${e.title}${e.start ? ` at ${clockOf(min(e.start))}` : ', all day'}`, at = (p) => { try { return new URL('../../' + p, import.meta.url).href; } catch (_) { return p; } }, HREF = [{ href: at('renaissance/planner.html'), label: 'Planner' }];
  /** is it a question for this file? Reads only, and at once: front.js asks before it sends anything to an AI */
  function has(t0) { if (ofCal(t0)) return true; const w = named(t0); return !!w && [...arr(obj(rd('ren.planner.v2')).events).map((e) => obj(e).title), ...arr(obj(rd('ren.personal.google.events')).events).map((e) => obj(e).t)].some((x) => typeof x === 'string' && fits(w, x)); }
  async function hear(t0) {
    const k = ofCal(t0), w = k ? null : named(t0); if (!k && !w) return null;
    if (w) { if (!has(t0)) return null; const d0 = localDay(nowMs()), R = await read(d0, addDays(d0, 120)).catch(() => null), e = R && R.E.sort((a, b) => (a.day + a.start).localeCompare(b.day + b.start)).find((x) => fits(w, x.title)); if (!e) return null; const s = `${cap(e.title)}: ${dayWord(e.day, d0)}${e.start ? ` at ${clockOf(min(e.start))}` : ''}.`; return { intent: 'k_cal', text: s, say: s, private: true, from: 'Your Planner, on this device', links: HREF }; }
 const t = low(t0).replace(/’/g, "'"), today = localDay(nowMs()), S = k === 'next' ? { from: today, to: addDays(today, 60), name: 'the next 60 days' } : span(t, today); if (!S && k !== 'linked') return null;
    const R = await read(S ? S.from : today, S ? S.to : today).catch(() => null); if (!R) return null; const days = []; for (let d = S ? S.from : today; d <= (S ? S.to : today) && days.length < 8; d = addDays(d, 1)) days.push(d);
    const mac = await engine(days, R.E), linked = !!R.google || mac === true, old = R.google && mac !== true && nowMs() - R.google > 36e5 ? `Google was last read ${dayWord(localDay(R.google), today)} at ${clockOf(min(hm(new Date(R.google))))}. Open Personal to read it again.` : '';
    const out = (text, x) => ({ intent: 'k_cal', text, say: text.split('\n').slice(0, 3).join(' ').replace(/"/g, ''), private: true, from: 'Your Planner, on this device', links: linked && !old ? HREF : [...HREF, { href: at('renaissance/personal.html'), label: linked ? 'Personal' : 'Connect a calendar' }], ...(x || {}) }), NO = mac === null && !R.google ? 'I only looked in your Planner: I could not check for a connected calendar just now.' : 'No Google or Apple calendar is connected, so I only see your own Planner.';
    if (k === 'linked') return out(linked ? `Yes. ${R.google ? 'I read your Google events' : 'I read the calendar on your Mac'} and your Planner.${old ? '\n' + old : ''}` : mac === null ? NO : 'No. I only see your own Planner. Connect Google Calendar on your Personal page and I read it from then on.');
    const seen = new Set(), E = R.E.filter((e) => { const id = `${e.day}|${low(e.title)}`; return seen.has(id) ? false : seen.add(id); }).sort((a, b) => (a.day + (a.start || '00:00')).localeCompare(b.day + (b.start || '00:00'))), many = S.from !== S.to, nowT = hm(new Date(nowMs()));
    const limit = linked ? old : !E.length || told !== today ? NO : ''; if (!linked) told = today;
    if (k === 'next') { const e = E.find((x) => !x.work && (x.day > today || !x.start || x.start >= nowT)); return out([e ? `Next: ${one(e)}, ${dayWord(e.day, today)}.` : 'Nothing is coming up.', limit].filter(Boolean).join('\n')); }
    const name = S.name || dayWord(S.from, today), due = R.T.length ? `${R.T.length === 1 ? 'One task is' : `${R.T.length} tasks are`} due ${many ? 'by then' : name === 'today' || name === 'tomorrow' ? name : 'then'}: ${and(R.T.slice(0, 3).map((x) => x.text))}${R.T.length > 3 ? ` and ${R.T.length - 3} more` : ''}.` : '', on = name === 'today' || name === 'tomorrow' || S.name ? name.replace(/^the next/, 'in the next') : `on ${name}`;
    if (!E.length) return out([`Nothing on your calendar ${on}.`, due, limit].filter(Boolean).join('\n'));
    const by = many ? days.length < 8 ? days : [...new Set(E.map((e) => e.day))] : [S.from], L = by.map((d) => { const l = E.filter((e) => e.day === d); return l.length ? `${cap(dayWord(d, today))}: ${and(l.slice(0, MAX).map(one))}${l.length > MAX ? `, and ${n1(l.length - MAX, 'more', 'more')}` : ''}.` : ''; }).filter(Boolean);
    return out([...L.slice(0, 8), due, limit].filter(Boolean).join('\n'));
  }
  return { hear, has };
}
export default createCal;
