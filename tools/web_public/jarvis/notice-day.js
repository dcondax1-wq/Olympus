// THE DAY'S BOOKENDS AND THE COACH (12-30): good morning, good night, tomorrow, the week, one push a day, five sentences on the week, and "not now".
//   import { createDay, dayMatch } from './notice-day.js?v=3';
//   dayMatch(text) -> 'morning' | 'night' | 'tomorrow' | 'week' | 'review' | 'push' | 'noticed' | 'why' | 'later' | 'mute' | 'unmute' | 'earlier' | 'muted' | 'buy' | 'reach' | null      his words only
//   const Y = createDay({ storage?, now?, get?, world?, notice? });
//   Y.match(text) -> bool      await Y.answer(text, { offer }) -> { text, say, intent: 'day_*', private, from, links, file?, follow? } | null       offer = recall.js's own yes or no
//   Y.morning(D) / Y.night(D) / Y.tomorrow(D) / Y.week(D) / Y.review(D) / Y.push(D)      pure over notice.js data(): the same day gives the same words
// Spoken length: 2.6 words a second, so the morning stays under 95 words (37 s). Every number is counted from the data; a part with nothing in it is left out.
// A change (moving what is open to tomorrow) waits for his own yes. Never a trade, a size, the start script. PRIVATE: his plan, bills and memory stay on this phone.
// Test: tests/test_n1230_day.mjs. Plain ES2020, no DOM.
import { safe, sentences, dayName } from './now.js?v=12';
import { notice, createNotice, KINDS, holiday, fullDay, addDays, between, dow, dayWord, clockOf, usd, and, n1, localDay, WDL, sayOf, mirror, marketDays } from './notice.js?v=3';

const arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}), num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null), okDay = (s) => /^\d{4}-\d\d-\d\d$/.test(String(s || ''));
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), toMin = (s) => { const m = /^(\d\d):(\d\d)$/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; }, end = (s) => String(s || '').replace(/\s+/g, ' ').trim().replace(/[.!?,;:]+$/, '');
const cut = (s, n) => { const t = end(s); if (t.length <= (n || 60)) return t; const k = t.slice(0, n || 60); return k.slice(0, Math.max(16, k.lastIndexOf(' '))).replace(/[,;: ]+$/, ''); };
export const words = (s) => String(s || '').split(/\s+/).filter(Boolean).length;
export const MAX_WORDS = 95, WPS = 2.6;
const ORD = ['zeroth', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth'];

/* ------------------------------------------------------------------------------------------------ what he says */
const RX = [
  ['morning', /^(?:good ?morning|gm|morning|rise and shine|i(?:'?m| am) (?:up|awake)|just woke up|start my day|(?:give me |read me )?(?:my |the )?(?:morning|daily) brief(?:ing)?|brief me)$/],
  ['night', /^(?:good ?night|gn|night night|i(?:'?m| am) (?:going |off |heading )+to (?:bed|sleep)|(?:off|heading) to bed|going to (?:bed|sleep)|time for bed|(?:i(?:'?m| am) )?(?:done|finished) for (?:today|the day|tonight)|calling it a (?:day|night)|(?:close|end|wrap up|finish) (?:my|the) day|evening close|close (?:it )?out for (?:today|the day))$/],
  ['tomorrow', /^(?:run|walk|take|talk) me through tomorrow$|^(?:what does|how does) (?:my )?tomorrow look(?: like)?(?: now)?$|^what'?s tomorrow (?:look )?like$|^(?:give me |show me )?(?:my )?tomorrow$/],
  ['week', /^(?:run|walk|take|talk) me through (?:the|my|this|next) week$|^(?:what does|how does) (?:my|the|this|next) week look(?: like)?$|^(?:give me |show me )?(?:my|the) week ahead$/],
  ['review', /^(?:(?:give me |do |let'?s do )?(?:my |the |a )?weekly review|review my week|(?:give me )?my week in five sentences|how was my week)$/],
  ['push', /^(?:push me|give me (?:a|one|my) push|(?:what'?s |what is )?my push(?: for)?(?: today)?|kick me|motivate me|coach me|what(?:'s| is) the one thing(?: (?:today|i should do(?: today)?))?|one thing(?: today)?)$/],
  ['noticed', /^(?:what (?:did|do|have) you noticed?|(?:did|have) you noticed? anything|notice anything|(?:is there )?anything (?:i should|i need to|worth) know(?:ing)?(?: about)?|what should i know(?: (?:about )?(?:today|now|right now))?|what matters(?: (?:now|right now|today|most))?|anything on fire)$/],
  ['alarm', /^(?:set |give me |put |add |make )?(?:me )?(?:an? |the )?(?:alarm|calendar alarm|reminder)s? (?:for|on|about) (?:the |my )?(?:keep.?alives?|7.day clocks?|seven.day clocks?|clocks?|account clocks?|bot start)$|^(?:put|add) (?:the |my )?(?:keep.?alives?|7.day clocks?|clocks?) (?:in|on|to) my calendar$/],
  ['muted', /^what (?:did i|have i) (?:mute|muted|silence|silenced|switch(?:ed)? off)$|^what are you (?:not telling|keeping from) me$/],
  ['reach', /^(?:can|will|could|do) you (?:reach|notify|alert|text|call|ping|wake|warn|remind) me (?:when|if|while|even if|even when) .*(?:closed|shut|not open|locked|off|away|asleep)$|^(?:what can you do|do you work|can you hear me|are you listening|do you listen) (?:when|while|if) .*(?:closed|shut|locked|not open)$|^how (?:can|do|will) you (?:reach|notify|alert) me$/],
  ['buy', /^(?:should i|can i|i (?:want|need|would like|'?d like|have) to|i'?m (?:going to|gonna|about to|thinking (?:of|about))|let'?s|let me|i(?:'ll| will)|is it (?:smart|a good idea|worth it) to)\s*(?:buy(?:ing)?|get(?:ting)?|purchas(?:e|ing)|order(?:ing)?|start(?:ing)?)\s+(?:a |an |one |the )?(?:another|new|more|second|third|fourth|fifth|sixth|\d+ more|50k|25k|rapid|builder)?\s*(?:new |more |mffu |builder |rapid |eod |50k |25k )*(?:evals?|evaluations?|accounts?|prop (?:firm )?accounts?|challenges?)(?: (?:today|now|this week|tomorrow|tonight|again))?$/],
];
const LATER = /^(?:not now|later|not today|remind me (?:later|tomorrow)|tell me (?:later|tomorrow)|ask me (?:later|tomorrow)|leave it for (?:now|today))$/, MUTE = /^(?:stop|quit|do not|don'?t) (?:telling|tell|bothering|bother|reminding|remind|bugging|bug|nagging|nag|warn|warning) me (?:about|with|of) (.+)$|^(?:i don'?t (?:want to|need to) hear about|no more about|mute) (.+)$/, UNMUTE = /^(?:(?:you can |please )?(?:tell|remind|warn) me about (.+) again|unmute (.+)|start telling me about (.+)(?: again)?)$/, EARLIER = /^(?:tell|warn|remind) me (?:about (.+?) )?(?:earlier|sooner)(?: about (.+?))?(?: next time)?$/, WHY = /^(?:why (?:are|did) you (?:telling|tell|say|saying) (?:me )?(?:this|that)|why (?:this|that|now)|says who)$/;
const norm = (t) => String(t || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[?!.,]+/g, ' ').replace(/\s+/g, ' ').trim().replace(/^(?:(?:hey|ok|okay|so|and|please|jarvis|well|alright)\s+)+/, '').replace(/\s+(?:please|jarvis|now then|sir)$/g, '').trim();
// "stop telling me about ..." -> a kind of notice
const WORDS = { nodate: /\bpromises? (?:without|with no|that have no) (?:a )?(?:day|date)\b/, client: /\b(?:first|new|getting a|finding a) clients?\b|\bno clients?\b/, bill: /\bbills?|rent\b/, deadline: /\bdeadlines?|due (?:dates?|things?)\b/, promise: /\bpromises?\b/, owed: /\bowes?|owed\b/, moved: /\bput(?:ting)? off|moved|moving|postpon/, habit: /\bhabits?|streaks?\b/, goal: /\bgoals?\b/, clock: /\bclocks?|7 days?|seven days?|keep.?alives?\b/, pc: /\b(?:pc|computer)\b/, payout: /\bpay ?outs?\b/, lead: /\bleads?|agency|calls? to make\b/, waiting: /\bwaiting|open answers?\b/, date: /\bbirthdays?|dates\b/, pattern: /\bpatterns?|my trades\b/, streak: /\blosing\b/, usual: /\busual(?:ly)?|what i usually do\b/, hour: /\bbest hour\b/, good: /\bgood news\b/, year: /\ba year ago|anniversar/, decide: /\bdecisions?\b/, data: /\bold data|prices?\b/, soon: /\bappointments?|what starts soon\b/, room: /\baccounts?\b/ };
export const kindIn = (s) => { const t = norm(s); return Object.keys(WORDS).find((k) => WORDS[k].test(t)) || ''; };
/** what a sentence is for this file, his words only */
export function dayMatch(t0) {
  const t = norm(t0); if (!t || t.length > 120) return null; if (LATER.test(t)) return { k: 'later' }; if (WHY.test(t)) return { k: 'why' }; let m;
  if ((m = MUTE.exec(t))) { const w = end(m[1] || m[2]); return /^(?:this|that|it|these|those)$/.test(w) ? { k: 'mute', kind: '' } : kindIn(w) ? { k: 'mute', kind: kindIn(w) } : null; }
  if ((m = UNMUTE.exec(t))) { const w = end(m[1] || m[2] || m[3]); return /^(?:everything|all|all of it)$/.test(w) ? { k: 'unmute', kind: '' } : kindIn(w) ? { k: 'unmute', kind: kindIn(w) } : null; }
  if ((m = EARLIER.exec(t))) { const w = end(m[1] || m[2] || ''); return !w || /^(?:this|that|it)$/.test(w) ? { k: 'earlier', kind: '' } : kindIn(w) ? { k: 'earlier', kind: kindIn(w) } : null; }
  for (const [k, rx] of RX) if (rx.test(t)) return { k }; return null;
}

/* ------------------------------------------------------------------------------------------------ the pieces of a day */
const open = (D) => arr(D.tasks).filter((t) => !t.done && t.status !== 'someday' && t.status !== 'waiting');
const dueOn = (D, d) => open(D).filter((t) => t.due === d || t.top === d || (t.block && t.block.day === d)).sort((a, b) => (a.time || (a.block && a.block.start) || '99').localeCompare(b.time || (b.block && b.block.start) || '99') || (a.prio || 9) - (b.prio || 9));
const eventsOn = (D, d) => arr(D.events).filter((e) => e.day === d && !e.work), shiftOn = (D, d) => arr(obj(D.workDays)[d])[0] || (d === D.today ? arr(D.shift)[0] : d === addDays(D.today, 1) ? arr(D.shiftTomorrow)[0] : null) || null;
const doneOn = (D, d) => arr(D.tasks).filter((t) => t.done && num(t.doneAt) && localDay(t.doneAt) === d);
/** 'holiday' | 'weekend' | 'work' | 'free' */
export const kindOfDay = (D, d) => (holiday(d) && !holiday(d).half ? 'holiday' : shiftOn(D, d) ? 'work' : dow(d) === 0 || dow(d) === 6 ? 'weekend' : 'free');
const list = (l, n) => and(l.slice(0, n || 3).map((t) => cut(t.text || t.title))) + (l.length > (n || 3) ? `, and ${l.length - (n || 3)} more` : '');
const billsIn = (D, days) => arr(D.bills).filter((b) => okDay(b.due) && between(D.today, b.due) >= 0 && between(D.today, b.due) <= days).sort((a, b) => a.due.localeCompare(b.due)), sum = (l) => Math.round(l.reduce((a, x) => a + x.amount, 0) * 100) / 100;
/** the money in one line: bills first, then the nearest real money */
function money(D, days) {
  const b = billsIn(D, days == null ? 7 : days); if (b.length) return b.length === 1 ? `Money: ${b[0].name}, ${usd(b[0].amount)}, ${dayWord(b[0].due, D.today)}.` : `Money: ${n1(b.length, 'bill')} in the next ${n1(days == null ? 7 : days, 'day')}, ${usd(sum(b))} together, first ${b[0].name} ${dayWord(b[0].due, D.today)}.`;
  const r = arr(D.rows).find((x) => x.funded && num(x.go) != null && x.go > 0); return r ? `Money: ${r.name} is ${usd(Math.ceil(r.go))} from its first payout${D.off ? ', and it stands still while trading is off' : ''}.` : arr(D.bills).length ? 'Money: no bill this week.' : '';
}
/** ONE honest push: tied to a goal, a lead or the thing he keeps moving, with the reason counted. Never two days the same when there is another one */
export function pushOf(D, yesterday) {
  const l = [], free = arr(D.freeToday).find(([a, b]) => b - Math.max(a, D.min + 5) >= 25), at = free ? Math.ceil(Math.max(free[0], D.min + 5) / 15) * 15 : null, when = at != null && at + 25 <= free[1] ? ` You are free at ${clockOf(at)}.` : '';
  const lead = arr(D.leads).filter((x) => x.open && x.name).sort((a, b) => (b.usd || 0) - (a.usd || 0))[0]; if (lead) l.push({ id: `lead:${lead.name}`, text: `Call ${lead.name}. ${lead.usd ? `A yes is worth ${usd(lead.usd)} in the first year, more than anything else on your list.` : 'It is the one thing here that can bring a client.'}` });
  for (const g of arr(D.goals).filter((x) => !x.done).sort((a, b) => (a.deadline || '9999').localeCompare(b.deadline || '9999')).slice(0, 2)) {
    const t = arr(D.tasks).filter((x) => x.goal === g.id && x.done && num(x.doneAt)).map((x) => x.doneAt).sort((a, b) => b - a)[0], k = t ? between(localDay(t), D.today) : null, left = okDay(g.deadline) ? between(D.today, g.deadline) : null;
    l.push({ id: `goal:${g.id}`, text: g.next ? `25 minutes on "${cut(g.next)}", for your goal "${cut(g.title, 40)}".${k != null && k >= 3 ? ` The last step was ${n1(k, 'day')} ago.` : left != null && left >= 0 && left <= 60 ? ` ${n1(left, 'day')} left.` : ''}${when}` : `Your goal "${cut(g.title, 40)}" has no next step. Name one that takes 15 minutes, and do it today.` });
  }
  const m = open(D).map((t) => ({ t, n: arr(t.history).filter((h) => h && h.a === 'moved').length })).filter((x) => x.n >= 3).sort((a, b) => b.n - a.n)[0]; if (m) l.push({ id: `moved:${m.t.id}`, text: `Start with "${cut(m.t.text)}". You moved it ${m.n} times, so give it 15 minutes or drop it.${when}` });
  const top = dueOn(D, D.today)[0]; if (top) l.push({ id: `task:${top.id}`, text: `"${cut(top.text)}" first, before anything small.${when}` });
  if (!arr(D.goals).some((g) => !g.done)) l.push({ id: 'nogoal', text: 'You have no open goal here. Tell me one thing that should be true three months from now.' });
  return (l.length > 1 && l.find((x) => x.id !== yesterday)) || l[0] || { id: 'rest', text: 'Nothing to push today. Rest counts.' };
}

/* ------------------------------------------------------------------------------------------------ the bookends */
const fit = (parts, max) => { const l = parts.filter((p) => p && p.t); while (l.length > 2 && words(l.map((p) => p.t).join(' ')) > max) { let w = 0; for (let i = 1; i < l.length; i++) if (l[i].p >= l[w].p) w = i; l.splice(w, 1); } return l; };
const hello = (D, w) => `Good ${w || (D.min < 720 ? 'morning' : D.min < 1080 ? 'afternoon' : 'evening')}${D.callme ? `, ${D.callme}` : ''}.`;
export function morning(D, o) {
  const k = kindOfDay(D, D.today), sh = shiftOn(D, D.today), T = dueOn(D, D.today), E = eventsOn(D, D.today).filter((e) => !e.start || toMin(e.start) >= D.min - 15), top = notice(D, {}, { all: true }).filter((x) => x.level === 'must' || x.level === 'soon')[0], late = open(D).filter((t) => okDay(t.due) && t.due < D.today), H = holiday(D.today), push = pushOf(D, o && o.yesterday), short = D.style === 'short';
  const day = k === 'holiday' ? `It is ${H.name}, and the market is closed.` : k === 'work' ? `You work ${clockOf(sh[0])} to ${clockOf(sh[1])}.` : k === 'weekend' ? `It is ${WDL[dow(D.today)]}, no shift.` : arr(Object.keys(obj(D.workDays))).some((d) => arr(D.workDays[d]).length) ? 'No shift today.' : '';
  const plan = [E.length ? `${cap(cut(E[0].title))}${E[0].start ? ` at ${clockOf(toMin(E[0].start))}` : ' today'}${E.length > 1 ? `, and ${n1(E.length - 1, 'more thing', 'more things')} in the calendar` : ''}.` : '', T.length ? (T.length === 1 ? `One task: ${cut(T[0].text)}.` : `${n1(T.length, 'task')}: ${list(T, 2)}.`) : ''].filter(Boolean).join(' ');
  const nothing = !top && !E.length && !T.length && !late.length && !billsIn(D, 3).length, pairs = push.id.split(':')[1], twice = top && (top.id.includes(pairs) || (push.id.startsWith('task') && T.length === 1));
  const parts = [{ p: 0, t: hello(D) + (day ? ' ' + day : '') }, top ? { p: 1, t: `What matters: ${sayOf(top)}` } : null, nothing ? { p: 1, t: k === 'weekend' || k === 'holiday' ? 'Nothing is due and nothing is waiting. The day is yours.' : 'Nothing is due today and nothing needs you.' } : null, plan ? { p: 2, t: plan } : null, late.length ? { p: 4, t: `${n1(late.length, 'thing')} from before ${late.length === 1 ? 'is' : 'are'} still open.` } : null,
    top && /^(?:bill|payout)$/.test(top.kind) ? null : { p: 5, t: money(D) }, (nothing && (k === 'weekend' || k === 'holiday')) || twice ? null : { p: 3, t: `Your push: ${push.text}` }];
  const l = fit(short ? parts.filter((p) => p && p.p < 4) : parts, short ? 60 : MAX_WORDS); return { text: l.map((p) => p.t).join('\n'), say: l.map((p) => p.t).join(' ').replace(/"/g, ''), push: push.id, kind: k, nothing, top };
}
export function night(D) {
  const base = D.min < 300 ? addDays(D.today, -1) : D.today, tm = addDays(base, 1), did = doneOn(D, base).concat(base !== D.today ? doneOn(D, D.today) : []), left = open(D).filter((t) => okDay(t.due) && t.due <= base && !t.recur), hab = arr(D.habits).filter((h) => h.today).length, E = eventsOn(D, tm), T = dueOn(D, tm).filter((t) => !left.includes(t)), sh = shiftOn(D, tm), k = kindOfDay(D, tm), c = arr(D.clock).find((x) => x.date >= D.et);
  const first = [E.filter((e) => e.start)[0] ? { at: toMin(E.filter((e) => e.start)[0].start), t: cut(E.filter((e) => e.start)[0].title) } : null, sh ? { at: sh[0], t: 'work' } : null].filter(Boolean).sort((a, b) => a.at - b.at)[0], need = c && fullDay(tm) && (c.date === tm || !Array.from({ length: Math.max(0, between(tm, c.date)) }, (_, i) => addDays(tm, i + 1)).some(fullDay));
  const parts = [{ p: 0, t: did.length ? `${n1(did.length, 'thing')} done today: ${list(did.slice().sort((a, b) => b.doneAt - a.doneAt), 3)}.` : hab ? `${n1(hab, 'habit')} kept today, no task ticked.` : 'Nothing was ticked off today. That happens.' }, left.length ? { p: 1, t: `Still open: ${list(left, 2)}.` } : null,
    need ? { p: 0, t: `Tomorrow is the last day that works for ${n1(c.names.length, 'account')}: have the PC on by 2:45 PM ET.` } : null, first ? { p: 1, t: `First thing tomorrow: ${first.t} at ${clockOf(first.at)}.` } : T.length ? { p: 1, t: `First thing tomorrow: ${cut(T[0].text)}.` } : { p: 2, t: k === 'holiday' ? `Tomorrow is ${holiday(tm).name}. Nothing is planned.` : 'Nothing is planned for tomorrow.' }, { p: 3, t: 'The rest is written down. Set it aside. Good night.' }];
  const l = fit(parts, MAX_WORDS); return { text: l.map((p) => p.t).join('\n'), say: l.map((p) => p.t).join(' ').replace(/"/g, ''), left, tomorrow: tm, first, kind: k };
}
function dayLine(D, d, o) {
  const sh = shiftOn(D, d), E = eventsOn(D, d), T = dueOn(D, d), b = arr(D.bills).filter((x) => x.due === d), H = holiday(d), c = arr(D.clock).filter((x) => x.date === d), bits = [];
  if (H) bits.push(`${H.name}, ${H.half ? 'the market closes early' : 'the market is closed'}`); if (sh) bits.push(`work ${clockOf(sh[0])} to ${clockOf(sh[1])}`); E.slice(0, 3).forEach((e) => bits.push(`${cut(e.title, 50)}${e.start ? ` at ${clockOf(toMin(e.start))}` : ''}`)); if (E.length > 3) bits.push(`${E.length - 3} more in the calendar`);
  if (T.length) bits.push(`due: ${list(T, o && o.long ? 4 : 2)}`); b.forEach((x) => bits.push(`${x.name}, ${usd(x.amount)}${x.autopay ? ' by autopay' : ''}`)); c.forEach((x) => bits.push(`last day of the 7-day clock for ${n1(x.names.length, 'account')}`)); return bits;
}
export function tomorrow(D) {
  const d = addDays(D.today, 1), bits = dayLine(D, d, { long: true }), free = arr(D.freeTomorrow).map(([a, b]) => ({ a, n: b - a })).sort((x, y) => y.n - x.n)[0], known = Object.values(obj(D.workDays)).some((l) => arr(l).length), fr = free && free.n >= 720 ? `Nothing has a fixed time.${!known && dow(d) > 0 && dow(d) < 6 && !holiday(d) ? ' If you work that day, tell me your hours once and I plan around them.' : ''}` : free && free.n >= 60 ? `Your longest free stretch starts at ${clockOf(free.a)}, ${n1(Math.floor(free.n / 60), 'hour')}.` : ''; const loose = dueOn(D, d).filter((t) => !t.time && !t.block);
  const L = [`${WDL[dow(d)]}, ${dayName(d).slice(4)}.${bits.length ? '' : ' Nothing is planned.'}`, ...bits.map((b) => cap(b) + '.'), bits.length || !fr ? fr : fr, loose.length ? `Put ${cut(loose[0].text)} there.` : ''].filter(Boolean); return { text: L.join('\n'), say: L.join(' ').replace(/"/g, ''), empty: !bits.length };
}
export function week(D) {
  const days = Array.from({ length: 7 }, (_, i) => addDays(D.today, i)), rows = days.map((d) => ({ d, bits: dayLine(D, d) })), full = rows.filter((r) => r.bits.length), busy = full.slice().sort((a, b) => b.bits.length - a.bits.length)[0], b = billsIn(D, 6), freeDays = rows.filter((r) => !r.bits.length).map((r) => r.d), top = notice(D, {}, { all: true }).find((x) => x.level === 'must' || x.level === 'soon');
  const L = full.map((r) => `${cap(dayWord(r.d, D.today))}: ${r.bits.join('; ')}.`); if (!L.length) L.push('Nothing is planned in the next seven days.');
  const sum2 = [busy && busy.bits.length > 1 && full.length > 1 ? `The full day is ${dayWord(busy.d, D.today)}.` : '', b.length ? `${n1(b.length, 'bill')}, ${usd(sum(b))}.` : '', freeDays.length && full.length ? `Nothing on ${and(freeDays.slice(0, 3).map((d) => dayWord(d, D.today)))}.` : ''].filter(Boolean).join(' '); if (sum2) L.push(sum2);
  const say = [`${n1(full.length, 'day')} with something in the next seven.`, ...full.slice(0, 3).map((r) => `${cap(dayWord(r.d, D.today))}: ${r.bits.slice(0, 2).join(', ')}.`), sum2, top ? `What matters most: ${top.text}` : ''].filter(Boolean).join(' '); return { text: L.join('\n'), say: (full.length ? say : L.join(' ')).replace(/"/g, ''), empty: !full.length };
}
/** the week in five sentences: done, money, what slipped, a habit or a run, the one thing for next week */
export function review(D) {
  const wd = dow(D.today), start = addDays(D.today, -((wd + 6) % 7)), inR = (t, a, b) => num(t) && localDay(t) >= a && localDay(t) <= b, T = arr(D.tasks), now = T.filter((t) => t.done && inR(t.doneAt, start, D.today)), before = T.filter((t) => t.done && inR(t.doneAt, addDays(start, -7), addDays(D.today, -7))), moved = open(D).filter((t) => arr(t.history).some((h) => h && h.a === 'moved' && inR(h.t, start, D.today))), late = open(D).filter((t) => okDay(t.due) && t.due < D.today);
  const real = arr(D.trades).filter((x) => (x.src === 'real' || x.src === 'live') && inR(x.t, start, D.today)), won = arr(D.leads).filter((l) => l.won && l.won >= start && l.won <= D.today), called = arr(D.leads).filter((l) => l.last && l.last >= start && l.last <= D.today), h = arr(D.habits).filter((x) => x.per === 'day').sort((a, b) => b.days14 - a.days14)[0], p = pushOf(D);
  const s1 = now.length ? `You finished ${n1(now.length, 'thing')} this week, ${now.length === before.length ? 'the same as' : now.length > before.length ? `${now.length - before.length} more than` : `${before.length - now.length} fewer than`} by this day last week.` : `Nothing was ticked off this week${before.length ? `, against ${before.length} by this day last week` : ''}.`;
  const s2 = won.length ? `Money: ${and(won.map((l) => l.name).slice(0, 2))} said yes${won[0].usd ? `, ${usd(won.reduce((a, l) => a + (l.usd || 0), 0))} in the first year` : ''}.` : real.length ? `Money: ${n1(real.length, 'real trade')}, ${usd(Math.round(real.reduce((a, x) => a + x.usd, 0)))}.` : `Money: no real trade on file this week${D.off ? ', trading is off by your own choice' : ''}${called.length ? `, and you spoke with ${n1(called.length, 'lead')}` : arr(D.leads).length ? ', and no lead was called' : ''}.`;
  const s3 = moved.length ? `What slipped: ${cut(moved[0].text)}${moved.length > 1 ? ` and ${n1(moved.length - 1, 'other', 'others')}` : ''}.` : late.length ? `Still late: ${cut(late[0].text)}${late.length > 1 ? ` and ${n1(late.length - 1, 'other', 'others')}` : ''}.` : 'Nothing slipped.';
  const s4 = h ? `${cap(cut(h.name, 40))} on ${h.days14} of the last 14 days.` : arr(D.goals).filter((g) => !g.done).length ? `${n1(arr(D.goals).filter((g) => !g.done).length, 'goal')} open, ${arr(D.goals).filter((g) => !g.done && !g.next).length} without a next step.` : 'You have no goal written down here, and that is the first thing I would change.';
  const s5 = `Next week, one thing: ${p.id.startsWith('lead') ? `call ${p.id.slice(5)} on Monday` : p.id.startsWith('goal') ? (arr(D.goals).find((g) => `goal:${g.id}` === p.id) || {}).next ? cut(arr(D.goals).find((g) => `goal:${g.id}` === p.id).next) : 'give your goal a next step' : p.id.startsWith('moved') ? 'do or drop what you keep moving' : p.id.startsWith('task') ? cut(dueOn(D, D.today)[0].text) : 'write one goal down'}.`;
  const L = [s1, s2, s3, s4, s5]; return { text: L.join('\n'), say: L.join(' ').replace(/"/g, ''), n: 5 };
}
/** "I want to buy another account": the count, the price and what the tests say. It disagrees when the numbers do */
export function buyBack(D, roi) {
  const L = arr(D.ledger).filter((a) => okDay(a.bought)), mo = D.today.slice(0, 7), names = L.filter((a) => a.bought.slice(0, 7) === mo).length + L.reduce((n, a) => n + arr(a.resets).filter((r) => String(obj(r).day || '').slice(0, 7) === mo).length, 0), next = names + 1, paid = L.reduce((a, x) => a + (num(x.usd) || 0) + arr(x.resets).reduce((y, r) => y + (num(obj(r).usd) || 0), 0), 0), best = obj(obj(roi).best), evals = L.filter((a) => a.stage === 'eval').length; if (!L.length) return null;
  const s = [next >= 2 ? `I would not. That would be the ${ORD[next] || next + 'th'} account this month, and the odds have not changed.` : `I would not. You hold ${n1(L.length, 'account')} already, and the odds have not changed.`, best.short ? sentences(best.short).join(' ') : '', `You have paid ${usd(Math.round(paid * 100) / 100)} for ${L.length} so far, and ${evals === 1 ? 'one is' : `${evals} are`} still in the eval.`, D.off ? 'Trading is off, so a new one would only add another 7-day clock.' : 'Your own rule: no new one until one is lost.'].filter(Boolean); return { text: s.join('\n'), say: [s[0], s[2], s[3]].join(' ') };
}
const REACH = ['When JARVIS is closed, an iPhone does not let a page talk, listen or wake itself up. So I will not promise that.', 'What does reach you: alerts your own PC sends (a stopped bot, a trade, an account clock), if the PC is on, JARVIS is on your Home Screen and alerts are allowed.', 'What always rings: an alarm in your own Calendar. Say "remind me" with a time and tap Add to my calendar, and your phone rings even with JARVIS closed.', 'Bills, promises and your plan never leave this phone, so no alert can carry them. I tell you when you open me.'];

/* ------------------------------------------------------------------------------------------------ an alarm that rings without JARVIS (a calendar file) */
const esc = (s) => String(s || '').replace(/[\\;,]/g, (c) => '\\' + c).replace(/\n/g, '\\n').slice(0, 180), stamp = (d, m) => { const D2 = m >= 1440 ? addDays(d, 1) : d, x = ((m % 1440) + 1440) % 1440; return `${D2.replace(/-/g, '')}T${String(Math.floor(x / 60)).padStart(2, '0')}${String(x % 60).padStart(2, '0')}00`; };
/** items: [{ title, day, min, lead }] (his own clock) -> { name, mime, text } */
export function alarmFile(items, nowMs) {
  const z = new Date(nowMs).toISOString().replace(/[-:]/g, '').replace(/\.\d+/, ''), ev = items.filter((x) => okDay(x.day) && num(x.min) != null).slice(0, 8).map((x, i) => ['BEGIN:VEVENT', `UID:jarvis-${x.day}-${x.min}-${i}@olympus`, `DTSTAMP:${z}`, `DTSTART:${stamp(x.day, x.min)}`, `DTEND:${stamp(x.day, x.min + 15)}`, `SUMMARY:${esc(x.title)}`, 'BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${esc(x.title)}`, `TRIGGER:-PT${Math.max(0, x.lead || 0)}M`, 'END:VALARM', 'END:VEVENT'].join('\r\n'));
  return ev.length ? { name: 'jarvis-alarms.ics', mime: 'text/calendar', text: ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//JARVIS//EN', 'CALSCALE:GREGORIAN', ...ev, 'END:VCALENDAR', ''].join('\r\n') } : null;
}

export function createDay(o0) {
  const o = obj(o0), nowMs = () => { const t = typeof o.now === 'function' ? +o.now() : Date.now(); return Number.isFinite(t) ? t : Date.now(); }, N = o.notice || createNotice(o), store = () => { if (o.storage) return o.storage; try { return localStorage; } catch (_) { return null; } };
  const FROM = 'Your Planner, bills and what you told me, on this phone | the PC\'s last report', reply = (k, text, x) => ({ intent: 'day_' + k, private: true, from: FROM, links: [], ...(x || {}), text: safe(text), say: safe((x && x.say) || text) });
  const recent = () => { const s = N.state(), l = s.last && s.last.id ? s.last : null; return l && nowMs() - l.t < 20 * 60e3 ? l : null; };
  function match(t) { const m = dayMatch(t); if (!m) return false; if (/^(?:later|why)$/.test(m.k) || (/^(?:mute|earlier)$/.test(m.k) && !m.kind)) return !!recent(); return true; }
  async function data() { const D = await N.data(); const p = typeof o.prefs === 'function' ? obj(o.prefs()) : {}; D.callme = p.name ? cut(p.name, 24) : ''; D.style = p.style || ''; return D; }
  /** his open things go to tomorrow, after his yes; taken back with undo */
  function moveAll(left, tm) {
    const K = 'ren.planner.tasks', was = store().getItem(K); let l; try { l = JSON.parse(was || '[]'); } catch (_) { return null; } if (!Array.isArray(l)) return null; const ids = new Set(left.map((t) => t.id)); let n = 0;
    for (const t of l) if (t && ids.has(t.id) && !t.done) { const from = t.due || 'no date'; t.due = tm; t.top = ''; if (t.block && t.block.day < tm) t.block = null; t.history = arr(t.history).concat({ t: nowMs(), a: 'moved', d: `${from} -> ${tm}` }).slice(-40); n++; }
    if (!n) return null; try { store().setItem(K, JSON.stringify(l)); } catch (_) { return null; } return { n, back: () => { try { store().setItem(K, was); return true; } catch (_) { return false; } } };
  }
  async function answer(t, x) {
    const m = dayMatch(t); if (!m || !match(t)) return null; const last = recent(), s = N.state();
    switch (m.k) {
      case 'later': N.later(last.id); return reply('later', 'Fine. Tomorrow then, if it still matters.', { from: '' });
      case 'mute': { const k = m.kind || last.kind, w = N.mute(k); return w ? reply('mute', `Done. Nothing more from me about ${w}. Say "tell me about ${w} again" and it is back.${k === 'clock' ? '\nOne warning: a missed 7-day clock can cost you the accounts.' : ''}`, { from: '' }) : null; }
      case 'unmute': N.unmute(m.kind); return reply('mute', m.kind ? `Back on: ${KINDS[m.kind].name}.` : 'Back on, all of it.', { from: '' });
      case 'earlier': { const k = m.kind || last.kind, d = N.earlier(k); return d ? reply('earlier', `From now on I tell you about ${KINDS[k].name} up to ${n1(d, 'day')} ahead.`, { from: '' }) : null; }
      case 'why': return reply('why', `${last.why || last.text}`, {});
      case 'muted': { const g = N.settings(); return reply('muted', [g.muted.length ? `You switched off: ${and(g.muted.map((y) => y.name))}.` : 'Nothing is switched off.', g.earlier.length ? `Earlier than usual: ${and(g.earlier.map((y) => `${y.name}, ${n1(y.days, 'day')}`))}.` : ''].filter(Boolean).join('\n'), { from: '' }); }
      case 'reach': return reply('reach', REACH.join('\n'), { say: `${REACH[0]} ${REACH[2]}`, private: false, from: 'What an iPhone allows a page to do', follow: ['Remind me at 8 AM to check the PC'] }); default:
    }
    const D = await data(); if (!okDay(D.today)) return null;
    if (m.k === 'noticed') { const l = notice(D, s, { all: true }); if (l[0]) N.shown(l[0]); return l.length ? reply('noticed', l.map((y) => `${y.text} ${y.why}${y.do ? ' ' + y.do : ''}`).join('\n'), { say: l.map((y, i) => (i ? y.text : sayOf(y))).join(' ').replace(/"/g, ''), private: l.some((y) => y.private), follow: l.map((y) => y.ask).filter(Boolean).slice(0, 2) }) : reply('noticed', 'Nothing that needs you. I looked at your accounts, bills, promises, deadlines and leads.', {}); }
    if (m.k === 'morning') { const y = obj(s.push), r = morning(D, { yesterday: y.d && y.d < D.today ? y.id : '' }); if (y.d !== D.today) N.keep('push', { d: D.today, id: r.push }); if (r.top) N.shown(r.top); return reply('morning', r.text, { say: r.say, follow: ['Run me through the week'] }); }
    if (m.k === 'night') {
      const r = night(D), file = r.first && r.first.at != null ? alarmFile([{ title: cap(r.first.t), day: r.tomorrow, min: r.first.at, lead: 60 }], nowMs()) : null;
      if (r.left.length && x && typeof x.offer === 'function') { const n = r.left.length, ask = `Move ${n === 1 ? 'it' : `all ${n}`} to tomorrow?`, body = r.text.split('\n').slice(0, -1).join('\n'); return x.offer(`${body}\n${ask}`, () => { const d = moveAll(r.left, r.tomorrow); return d ? { ...reply('moved', `Moved, ${n1(d.n, 'thing')}. The rest is written down. Good night.`, {}), back: d.back, backSay: 'Back on their old day.' } : reply('moved', 'That could not be saved. Nothing changed. Good night.', {}); }, { say: `${body.replace(/\n/g, ' ')} ${ask}`.replace(/"/g, ''), from: FROM, intent: 'day_night' }); }
      return reply('night', r.text, { say: r.say, ...(file ? { file } : {}) });
    }
    if (m.k === 'tomorrow') { const r = tomorrow(D); return reply('tomorrow', r.text, { say: r.say }); } if (m.k === 'week') { const r = week(D); return reply('week', r.text, { say: r.say }); } if (m.k === 'review') { const r = review(D); return reply('review', r.text, { say: r.say }); }
    if (m.k === 'push') { const p = pushOf(D, obj(s.push).d && obj(s.push).d < D.today ? obj(s.push).id : ''); if (obj(s.push).d !== D.today) N.keep('push', { d: D.today, id: p.id }); return reply('push', p.text, { say: p.text.replace(/"/g, '') }); }
    if (m.k === 'alarm') {
      const c = arr(D.clock).filter((y) => okDay(y.date) && y.date >= D.et && arr(y.names).length)[0], days = c ? marketDays(D.et, c.date).filter((d) => d !== D.et || D.etMin < 840) : []; if (!c) return reply('alarm', 'No account has a 7-day clock running right now, so there is nothing to ring for.', { private: false, from: "The PC's last report" }); if (!days.length) return reply('alarm', `The clock ends ${dayWord(c.date, D.et)} and there is no market day left with time for an alarm. Ask Claude now.`, { private: false, from: "The PC's last report" });
      const off = ((D.min - D.etMin + 2160) % 1440) - 720, last = days[days.length - 1], use = [...new Set([days[0], last])], file = alarmFile(use.map((d) => ({ title: `PC on by 2:45 PM ET: ${n1(c.names.length, 'account')} ${c.names.length === 1 ? 'needs' : 'need'} a trade`, day: d, min: 840 + off, lead: 0 })), nowMs());
      return reply('alarm', `Here ${use.length > 1 ? 'are two alarms' : 'is an alarm'} for 2:00 PM ET: ${and(use.map((d) => dayWord(d, D.et)))}.\nTap Add to my calendar and your phone rings even with JARVIS closed. The PC has to be on by 2:45 PM ET, the bot does the rest.`, { private: false, from: "The PC's last report", file });
    }
    if (m.k === 'buy') { let roi = null; try { roi = await (o.get || (await import('./now.js?v=12')).createNow({}).get)('nq/roi.json'); } catch (_) { roi = null; } const r = buyBack(D, roi); return r ? reply('buy', r.text, { say: r.say, private: false, from: 'Your account ledger and the test results' }) : null; }
    return null;
  }
  return { match, answer, data, notice: N, morning, night, tomorrow, week, review, push: pushOf };
}
export default createDay;
