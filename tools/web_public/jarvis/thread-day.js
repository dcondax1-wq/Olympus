// THE DAY LAST TALKED ABOUT, AND HIS TOWN (12-30): "When am I free tomorrow", "what about between the dentist and 3", "put the gym in there at 11", "nah make it noon"; "Which city?" "Portland" "and Saturday?"
//   const T = createThread({ storage, now, data, town })      data() = notice.js data()      town() = the town he told, or ''
//   T.hear(text)      every message, before anything answers: remembers the day in it for ten minutes
//   T.match(text) -> bool      T.answer(text, { offer }) -> { text, say, intent, private, from } | null      T.open() -> the line for a thing that still waits for his yes
// A thing goes into the Planner only on his yes, with undo. The town stays in localStorage ('jarvis.town'); only the free weather service hears it, like tools.js already does. Test: tests/test_n1230_thread.mjs
import { placeish } from './make/towns.js';
const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}), KEEP = 600e3, KEY = 'jarvis.town', TASKS = 'ren.planner.tasks';
const LONG = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const pad = (n) => String(n).padStart(2, '0'), ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`, plus = (day, n) => { const [y, m, d] = day.split('-').map(Number); return ymd(new Date(y, m - 1, d + n, 12)); }, wd = (day) => { const [y, m, d] = day.split('-').map(Number); return new Date(y, m - 1, d, 12).getDay(); };
const hm = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`, mins = (s) => { const m = /^(\d\d):(\d\d)$/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; }, said = (m) => (m === 720 ? 'noon' : `${((Math.floor(m / 60) + 11) % 12) + 1}:${pad(m % 60)} ${m % 1440 < 720 ? 'AM' : 'PM'}`), long = (n) => { const h = Math.floor(n / 60), m = n % 60; return [h ? `${h} hour${h === 1 ? '' : 's'}` : '', m ? `${m} minutes` : ''].filter(Boolean).join(' and '); };
const clean = (t) => String(t || '').replace(/[\u2018\u2019]/g, "'").replace(/\s+/g, ' ').trim().replace(/[?!.,\s]+$/, ''), bare = (t) => clean(t).replace(/^(?:(?:hey|ok|okay|so|and|well|please|jarvis|now|then|actually|alright|cool|nice|great)[, ]+)+/i, '');
/** the clock in his words -> { m: minutes, sure: am or pm was said } */
export function clockIn(s) { const t = String(s || '').toLowerCase(); if (/\bnoon\b/.test(t)) return { m: 720, sure: true }; if (/\bmidnight\b/.test(t)) return { m: 0, sure: true }; const m = /\b(\d{1,2})(?::(\d\d))? ?(a\.?m\.?|p\.?m\.?)?(?![\d%])/.exec(t); if (!m || +m[1] > 23 || +(m[2] || 0) > 59) return null; let h = +m[1]; const ap = (m[3] || '')[0]; if (ap === 'p' && h < 12) h += 12; if (ap === 'a' && h === 12) h = 0; return { m: h * 60 + +(m[2] || 0), sure: !!ap || h > 12 }; }
export function dayIn(t, today) { const s = String(t || '').toLowerCase(); if (/\bday after tomorrow\b/.test(s)) return plus(today, 2); if (/\b(?:tomorrow|tmrw|tmr)\b/.test(s)) return plus(today, 1); if (/\b(?:today|tonight)\b/.test(s)) return today; const m = /\b(sun|mon|tues|wednes|thurs|fri|satur)day\b/.exec(s); if (!m) return ''; const n = LONG.indexOf(m[0]); return plus(today, ((n - wd(today) + 7) % 7) || 7); }
const PUT = /^(?:can you |could you |let'?s )?(?:put|add|fit|squeeze|stick|schedule|book|drop|slot|throw) (?:in )?(?:my |the |a |an |some )?(.{2,60}?) (?:in )?(?:there|then|in between|in that (?:gap|slot|time|window)|in the gap|that day)(?:,? ?(?:at |around |for )?(noon|midnight|\d{1,2}(?::\d\d)? ?(?:[ap]\.?m\.?)?))?$/i;
const FIX = /^(?:(?:no|nah|nope|hmm|wait|sorry|make|let'?s)[, ]+)*(?:(?:make|move|do|say|put|change) (?:it|that) ?(?:to |at |for )?|(?:at|do|rather) )?(noon|midnight|\d{1,2}(?::\d\d)? ?(?:[ap]\.?m\.?)?)(?: instead| then| rather)?$/i, SPAN = /^(?:what about|how about|am i free|is it free|anything|do i have (?:time|anything))? ?(?:in )?between (.{1,40}?) and (.{1,40})$/i;
const BED = /\b(?:what time|when)\b.*\b(?:go to (?:bed|sleep)|sleep|in bed|bed ?time)\b|\bbed ?time\b.*\b(?:for|if)\b/i, UP = /\b(?:up|wake|woken?|awake|alarm)\b[^\d]{0,24}(\d{1,2}(?::\d\d)? ?(?:[ap]\.?m\.?)?|noon)/i, SLEPT = /^how (?:much|long|many hours)\b.*\b(?:sleep|that|i get)\b.*?\b(?:at|by|until|till) (midnight|\d{1,2}(?::\d\d)? ?(?:[ap]\.?m\.?)?)$/i, WAKE = /^(?:(?:can you |please )?(?:wake me(?: up)?|get me up|set (?:an|the|my) alarm)(?: then| for (?:that|then)| at that time)?)$/i;
const SHORT = /^(?:(?:the )?same(?: thing)?|that|it|say (?:it|that)|give me that)(?: again)?,? (?:but )?(?:shorter|short|in one line|quicker)$/i, NEAR = /^(?:what(?:'s| is) (?:first|next|after(?: that)?|then|last)|(?:and )?(?:after that|then what|then)|(?:and )?what(?:'s| is) after that)$/i;
const WX = /\b(?:weather|forecast|rain\w*|snow\w*|jacket|umbrella|coat|how (?:cold|hot|warm)|temperature)\b/i, NOTWX = /\b(?:kalshi|market|bet|bets|in (?!the\b|a\b|an\b|this\b|that\b)[A-Z])/, TOWN = /^(?:(?:it'?s|i'?m in|i live in|in|for|near|use) )?([A-Za-z][A-Za-z.'-]*(?: [A-Za-z][A-Za-z.'-]*){0,3})(?:, ?([A-Za-z ]{2,20}))?$/, NOTOWN = /^(?:yes|yeah|yep|no|nope|nah|ok|okay|sure|thanks?|thank you|stop|cancel|never ?mind|what|why|who|when|where|how|help|forget it|not now|later|here|home|there|today|tomorrow|tonight|i|you|it|good|nice|cool|great|none|nothing|idk|dunno)\b/i;

// a waiting question only takes an answer that looks like one: a line with a question word, a doing word or the weather itself in it is no town (12-31: "whats the weather tomorrow" was kept as one)
const NOPLACE = /\?|\b(?:a|an|some|any|flip|roll|toss|pick|draw|sing|spell|translate|convert|define|explain|split|count|joke|coin|dice|timer|notes?|tasks?|lists?|emails?|texts?|get|buy|lets|check|read|write|send|look|search|sleep|wake|remember|practice|plan|money|music|whats?|hows?|whens?|wheres?|whos?|why|which|do|does|did|is|are|am|was|will|can|could|should|would|weather|forecast|rain\w*|snow\w*|jacket|umbrella|coat|temperature|need|want|remind|set|add|open|show|tell|make|play|call|text|write|note|timer|alarm|list|today|tomorrow|tonight|morning|money|trade|trading|bots?|account|tired|hungry|sorry|like|have|get|know|think|going|my|me|we|he|she|they|it|that|this|not|never|please|about)\b/i;

export function createThread(o) {
  const now = () => (typeof o.now === 'function' ? +o.now() : Date.now()), st = () => { if (o.storage) return o.storage; try { return localStorage; } catch (_) { return null; } }, rd = (k) => { try { return JSON.parse(st().getItem(k) || 'null'); } catch (_) { return null; } }, today = () => ymd(new Date(now()));
  let day = null, ask = null, held = null, wx = null, last = '', bed = null, plan = null; const fresh = (x) => !!x && now() - x.at < KEEP;
  const name = (d) => { const n = Math.round((new Date(d + 'T12:00') - new Date(today() + 'T12:00')) / 864e5); return n === 0 ? 'today' : n === 1 ? 'tomorrow' : `${LONG[wd(d)][0].toUpperCase()}${LONG[wd(d)].slice(1)}, ${MO[+d.slice(5, 7) - 1]} ${+d.slice(8)}`; };
  const town = () => String(obj(rd(KEY)).name || (typeof o.town === 'function' ? o.town() : '') || ''), located = () => Number.isFinite(+obj(obj(rd('jarvis.tools')).last).lat) && obj(obj(rd('jarvis.tools')).last).lat != null;
  function hear(t0) {
    const t = clean(t0); if (!t || t === last) return; last = t; const d = dayIn(t, today()); if (d) day = { d, at: now() }; const more = fresh(wx) && follow(t);
    if (WX.test(t) && !NOTWX.test(clean(t0))) { wx = { at: now(), day: said2(t) }; ask = !town() && !located() ? { at: now() } : null; } else if (!more && !(fresh(ask) && townOf(t))) { wx = null; ask = null; }
    if (plan && !NEAR.test(bare(t)) && !SHORT.test(bare(t))) plan = null; if (bed && !FIX.test(bare(t)) && !SLEPT.test(bare(t)) && !WAKE.test(bare(t))) bed = null;
    if (held && !FIX.test(bare(t)) && !SPAN.test(bare(t)) && !/\b(?:tomorrow|look|day)\b/i.test(t)) held = null;
  }
  const said2 = (t) => { const d = dayIn(t, today()); return !d || d === today() ? 'today' : d === plus(today(), 1) ? 'tomorrow' : LONG[wd(d)]; };
  const follow = (t) => /^(?:(?:and|what about|how about|then|for)[, ]+)*(?:on )?(?:today|tonight|tomorrow|(?:sun|mon|tues|wednes|thurs|fri|satur)day)(?: (?:morning|afternoon|evening|night))?$/i.test(clean(t)), townOf = (t) => { const m = TOWN.exec(clean(t)); return m && !NOTOWN.test(clean(t)) && !NOPLACE.test(clean(t)) && placeish(clean(t)) && clean(t).length < 40 ? m[1].trim() : ''; };
  /** what stands at a fixed time that day, and what is free between waking and sleeping */
  function fixed(D, d) { const ev = arr(D.events).filter((e) => e.day === d && e.start).map((e) => ({ t: e.title, a: mins(e.start), b: mins(e.end) > mins(e.start) ? mins(e.end) : mins(e.start) + 60 })), T = arr(D.tasks).filter((x) => !x.done).flatMap((x) => (x.due === d && x.time ? [{ t: x.text, a: mins(x.time), b: mins(x.time) + (+x.est || 30) }] : x.block && x.block.day === d ? [{ t: x.text, a: mins(x.block.start), b: mins(x.block.end) }] : [])); return ev.concat(T, arr(obj(D.workDays)[d]).map(([a, b]) => ({ t: 'work', a, b }))).filter((x) => x.a != null && x.b != null).sort((x, y) => x.a - y.a); }
  const free = (F, a, b) => F.reduce((L, x) => L.flatMap(([p, q]) => (x.b <= p || x.a >= q ? [[p, q]] : [[p, x.a], [x.b, q]])).filter(([p, q]) => q - p >= 5), [[a, b]]);
  /** "11" of a day: the half of the day in which he is awake and free */
  function pick(D, d, c) { const W = D.wake || 420, S = D.sleep || 1320, F = fixed(D, d), L = c.sure ? [c.m] : [...new Set([c.m, (c.m + 720) % 1440])], ok = L.filter((m) => m >= W && m < S), open = ok.filter((m) => !F.some((x) => m >= x.a && m < x.b)); const m = open[0] ?? ok[0] ?? L[0]; return { m, hit: F.find((x) => m < x.b && m + 60 > x.a) }; }
  const R = (intent, text, x) => ({ intent, text, say: text.replace(/\n/g, ' ').replace(/"/g, ''), private: true, from: 'Your Planner, on this phone', links: [], ...(x || {}) });
  function match(t0) {
    const t = bare(t0); if (BED.test(t) && UP.test(t)) return true; if (fresh(bed) && (FIX.test(t) || SLEPT.test(t) || WAKE.test(t))) return true; if (fresh(plan) && SHORT.test(t)) return true; if (fresh(ask) && townOf(t)) return true; if (WX.test(t) && !NOTWX.test(clean(t0)) && !located() && town() && !/\bkalshi\b/i.test(t)) return true; if (fresh(wx) && follow(t0) && town() && !located()) return true;
    if (fresh(held) && FIX.test(t)) return true; if (!fresh(day)) return false; return PUT.test(t) || SPAN.test(t);
  }
  function keep(D, h) {
    const was = st().getItem(TASKS); let l; try { l = JSON.parse(was || '[]'); } catch (_) { return null; } if (!Array.isArray(l)) return null;
    l.push({ id: 'jt' + now().toString(36), text: h.t, due: h.d, time: hm(h.m), est: 60, created: now(), done: false }); try { st().setItem(TASKS, JSON.stringify(l)); } catch (_) { return null; } return { back: () => { try { st().setItem(TASKS, was || '[]'); return true; } catch (_) { return false; } } };
  }
  function propose(D, x) {
    const h = held, line = `${h.t}, ${name(h.d)} at ${said(h.m)}.${h.hit ? ` You have ${h.hit.t} at ${said(h.hit.a)}, so that is tight.` : ''}`;
    return x.offer(`${line} Add it?`, () => { const k = keep(D, h); held = null; return k ? { ...R('day_put', `Added: ${h.t}, ${name(h.d)} at ${said(h.m)}.\nSay "undo" now to take it back.`), back: k.back, backSay: 'Taken off again.' } : R('day_put', 'That could not be saved. Nothing changed.'); }, { say: `${line} Add it? Yes or no?`.replace(/"/g, ''), from: 'Your Planner, on this phone', intent: 'day_put' });
  }
  async function weather(place, d) {
    let r = null; try { const m = await import('./tools.js'), T = m.createTools({ storage: o.storage }); r = await T.run('get_weather', { place, day: d }); } catch (_) { r = null; }
    const e = obj(obj(r).result).error || obj(r).error; if (r && r.text && !e) return { ...R('tool_weather', r.text, { private: false, from: 'Open-Meteo' }), say: r.speak || r.text }; if (e && /couldn't find/.test(e)) { try { st().removeItem(KEY); } catch (_) { /* stays */ } ask = { at: now() }; return R('tool_weather', `I found no place called ${place}. Which town is it?`, { private: false, from: '' }); }
    return R('tool_weather', `I cannot reach the weather for ${place} right now. I keep the town, so just ask again when you have a signal.`, { private: false, from: '' });
  }
  // a wake time without am or pm is the morning; seven and a half hours, and nine for a long night
  const morning = (s) => { const c = clockIn(s); return c ? c.m : null; }, back = (m, n) => (m - n + 2880) % 1440, S = (t, x) => R('day_sleep', t, { from: 'Worked out here', private: false, ...(x || {}) });
  function sleepy(t) {
    let m; if (fresh(bed) && WAKE.test(t)) return S(`This page cannot ring while your iPhone is locked, so the alarm has to be the phone's own.\nSay: "Hey Siri, wake me up at ${said(bed.m)}".`, { say: `This page cannot ring while your iPhone is locked. Tell Siri: wake me up at ${said(bed.m)}.` });
    if (fresh(bed) && (m = SLEPT.exec(t))) { const c = clockIn(m[1]); if (!c) return null; const a = c.sure || c.m >= 720 ? c.m : c.m % 720 >= 360 ? c.m % 720 + 720 : c.m % 720, n = (bed.m - a + 1440) % 1440; bed.at = now(); return S(`${long(n)[0].toUpperCase()}${long(n).slice(1)}, from ${said(a)} to ${said(bed.m)}.${n < 420 ? ` ${said(back(bed.m, 450))} would give you seven and a half.` : ''}`); }
    m = fresh(bed) && !BED.test(t) ? FIX.exec(t) : UP.exec(t); const w = m ? morning(m[1]) : null; if (w == null) return null; bed = { at: now(), m: w }; return S(`In bed by ${said(back(w, 465))}. That is seven and a half hours of sleep before ${said(w)}, with 15 minutes to fall asleep.`);
  }
  function shorter(D) { const d = plan.d, L = fixed(D, d).filter((x) => x.t !== 'work').map((x) => `${x.t} at ${said(x.a)}`), T = arr(D.tasks).filter((x) => !x.done && x.due === d && !x.time && !x.block).map((x) => x.text), all = L.concat(T); plan.at = now(); return R('day_short', all.length ? `${name(d)[0].toUpperCase()}${name(d).slice(1)}: ${all.slice(0, 3).join(', ')}${all.length > 3 ? `, and ${all.length - 3} more` : ''}.` : `Nothing is planned ${name(d)}.`); }
  async function answer(t0, x) {
    const t = bare(t0); if ((BED.test(t) && UP.test(t)) || (fresh(bed) && (FIX.test(t) || SLEPT.test(t) || WAKE.test(t)))) { const r = sleepy(t); if (r) return r; } if (fresh(plan) && SHORT.test(t)) return shorter(await o.data());
    if (fresh(ask) && townOf(t)) { const n = townOf(t).replace(/(^|[\s-])([a-z])/g, (_, a, b) => a + b.toUpperCase()); ask = null; try { st().setItem(KEY, JSON.stringify({ name: n, at: now() })); } catch (_) { /* this time only */ } wx = { at: now(), day: (wx && wx.day) || 'today' }; return weather(n, wx.day); }
    if (WX.test(t) || (fresh(wx) && follow(t0))) { const d = dayIn(t, today()) || !wx ? said2(t) : wx.day; wx = { at: now(), day: d }; return weather(town(), d); }
    const D = await o.data();
    let m = fresh(held) && FIX.exec(t); if (m) { const c = clockIn(m[1]); if (!c) return null; const p = pick(D, held.d, c); held = { ...held, m: p.m, hit: p.hit, at: now() }; return propose(D, x); }
    if (!fresh(day)) return null; const d = day.d, F = fixed(D, d);
    if ((m = PUT.exec(t))) { const what = m[1].trim(), slot = free(F, d === D.today ? Math.max(D.wake || 420, D.min + 10) : D.wake || 420, D.sleep || 1320).sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0], c = m[2] ? clockIn(m[2]) : slot ? { m: Math.ceil(slot[0] / 15) * 15, sure: true } : null; if (!c) return R('day_put', `${name(d)[0].toUpperCase()}${name(d).slice(1)} has no free hour left. Which other day?`); const p = pick(D, d, c); held = { t: what[0].toUpperCase() + what.slice(1), d, m: p.m, hit: p.hit, at: now() }; return propose(D, x); }
    if ((m = SPAN.exec(t))) {
      const end = (s, late) => { const it = F.find((y) => clean(s).toLowerCase().replace(/^(?:the|my) /, '').split(' ').every((w) => y.t.toLowerCase().includes(w))); if (it) return late ? it.a : it.b; const c = clockIn(s); return c ? c : null; }; let a = end(m[1], false), b = end(m[2], true); if (a == null || b == null) return null;
      if (typeof a === 'object') a = pick(D, d, a).m; if (typeof b === 'object') b = b.sure ? b.m : b.m <= a ? b.m + 720 : b.m; if (b <= a) return null; const L = free(F, a, b), all = L.length === 1 && L[0][0] === a && L[0][1] === b, on = name(d)[0].toUpperCase() + name(d).slice(1);
      return R('day_span', all ? `${on} you are free from ${said(a)} to ${said(b)}, ${long(b - a)}.` : L.length ? `${on} between ${said(a)} and ${said(b)} you are free ${L.map(([p, q]) => `${said(p)} to ${said(q)}`).join(' and ')}.` : `Nothing is free ${name(d)} between ${said(a)} and ${said(b)}.`);
    }
    return null;
  }
  return { hear, match, answer, planned: (d) => { plan = { d, at: now() }; }, open: (d) => (fresh(held) && (!d || held.d === d) ? `Not in yet, it waits for your yes: ${held.t} at ${said(held.m)}.` : '') };
}
export default createThread;
