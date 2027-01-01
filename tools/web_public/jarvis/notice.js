// WHAT JARVIS NOTICES (12-30): reads what is already here (the published files, his Planner, his bills, what he told JARVIS, the clock) and finds at most three
// things worth saying now. Most days and most hours it finds nothing, and then it says nothing.
//   import { notice, createNotice } from './notice.js?v=3';
//   notice(D, S)  -> [{ id, kind, text, why, do, ask, level, usd, hours, sig, private }]      pure: the same data and the same clock give the same answer. 3 at most, best first
//        text one plain sentence   why the number behind it, and where it is from   do the one thing to do ('' = nothing)   ask his question to hear more
//        level 'must' (it costs money today or tomorrow) | 'soon' | 'tip' | 'good'            hours time left (null = no clock on it)
//   const N = createNotice({ storage?, now?, get?, world?, memory? });
//   await N.look({ all? })  -> the list, without what he already heard today          await N.data() -> D
//   N.shown(id) / N.later(id) / N.mute(kind) / N.earlier(kind) / N.unmute(kind) / N.settings()                       kept on this phone: 'jarvis.notice.v1'
//   N.mayTalk(ms) -> may it be said aloud now (his quiet hours, renaissance push settings 'jarvis.alerts.v1')
// Rank: dollars first (log scale), then the time left. Never the same thing twice in a day unless it changed. During his shift and at night only 'must' and what is due.
// Rules it never breaks: no trade, no size, no start script, no phrase (now.js safe() reads every line); numbers only from the data; everything out of his Planner, his
// bills and his memory is marked private and never leaves the phone. Plain ES2020, no DOM. Test: tests/test_n1230_notice.mjs (a year of invented days).
import { safe, sentences, createNow, dayName } from './now.js?v=12';
import { workOf, goalsOf } from './learn.js?v=2';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), arr = (x) => (Array.isArray(x) ? x : []), obj = (x) => (isObj(x) ? x : {}), num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const pad = (n) => String(n).padStart(2, '0');
export const addDays = (d, n) => { const [y, m, k] = d.split('-').map(Number), t = new Date(Date.UTC(y, m - 1, k + n)); return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`; };
export const between = (a, b) => { const f = (d) => { const [y, m, k] = d.split('-').map(Number); return Date.UTC(y, m - 1, k); }; return Math.round((f(b) - f(a)) / 864e5); };
export const dow = (d) => { const [y, m, k] = d.split('-').map(Number); return new Date(Date.UTC(y, m - 1, k)).getUTCDay(); };
const okDay = (s) => /^\d{4}-\d\d-\d\d$/.test(String(s || '')), toMin = (s) => { const m = /^(\d\d):(\d\d)$/.exec(String(s || '')); return m ? +m[1] * 60 + +m[2] : null; };
export const WDL = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
export const clockOf = (min) => `${Math.floor(min / 60) % 12 || 12}:${pad(min % 60)} ${min % 1440 < 720 ? 'AM' : 'PM'}`;
export const usd = (v) => { const a = Math.abs(v), c = Math.round(a * 100) % 100; return `${v < 0 ? '-' : ''}$${a.toLocaleString('en-US', { minimumFractionDigits: c ? 2 : 0, maximumFractionDigits: c ? 2 : 0 })}`; };
export const and = (l) => (l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1]);
export const n1 = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), low = (s) => String(s).toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
const cut = (s, n) => { const t = String(s || '').replace(/\s+/g, ' ').trim(); if (t.length <= (n || 70)) return t; const k = t.slice(0, n || 70); return k.slice(0, Math.max(20, k.lastIndexOf(' '))).replace(/[,;: ]+$/, ''); };
const HIDE = /\bblitz\b/i;
/** 'today' | 'tomorrow' | 'yesterday' | 'Friday' (within 6 days) | 'Mon Jan 4' */
export const dayWord = (d, today) => { const k = between(today, d); return k === 0 ? 'today' : k === 1 ? 'tomorrow' : k === -1 ? 'yesterday' : k > 1 && k < 7 ? WDL[dow(d)] : dayName(d); };

/* ------------------------------------------------------------------------------------------------ the days a keep-alive can run */
const nth = (y, m, wd, n) => { const f = dow(`${y}-${pad(m)}-01`); return `${y}-${pad(m)}-${pad(1 + ((wd - f + 7) % 7) + 7 * (n - 1))}`; };
const lastMon = (y, m) => { let d = addDays(`${y}-${pad(m + 1)}-01`, -1); while (dow(d) !== 1) d = addDays(d, -1); return d; };
const easter = (y) => { const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, g = Math.floor((8 * b + 13) / 25), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), n = h + l - 7 * m + 114; return `${y}-${pad(Math.floor(n / 31))}-${pad((n % 31) + 1)}`; };
const seen = (d) => (dow(d) === 6 ? addDays(d, -1) : dow(d) === 0 ? addDays(d, 1) : d), HOL = {};
/** US market holidays of a year, with their names ('half' = futures stop early, before the afternoon) */
export function holidays(y) {
  if (HOL[y]) return HOL[y]; const H = {}, put = (d, n, half) => { H[d] = { name: n, half: !!half }; }, th = nth(y, 11, 4, 4), x = `${y}-12-25`, j4 = `${y}-07-04`;
  if (dow(`${y}-01-01`) !== 6) put(seen(`${y}-01-01`), "New Year's Day"); put(nth(y, 1, 1, 3), 'Martin Luther King Day'); put(nth(y, 2, 1, 3), "Presidents' Day"); put(addDays(easter(y), -2), 'Good Friday'); put(lastMon(y, 5), 'Memorial Day'); put(seen(`${y}-06-19`), 'Juneteenth'); put(seen(j4), 'Independence Day'); put(nth(y, 9, 1, 1), 'Labor Day'); put(th, 'Thanksgiving'); put(seen(x), 'Christmas');
  for (const [d, n] of [[addDays(th, 1), 'the day after Thanksgiving'], [`${y}-12-24`, 'Christmas Eve'], [`${y}-07-03`, 'July 3']]) if (!H[d] && dow(d) > 0 && dow(d) < 6) put(d, n, true);
  return (HOL[y] = H);
}
export const holiday = (d) => holidays(+d.slice(0, 4))[d] || null;
/** a full market day: the keep-alive trades run in the afternoon, so an early close is not one */
export const fullDay = (d) => dow(d) > 0 && dow(d) < 6 && !holiday(d);
export const marketDays = (from, to) => { const l = []; for (let d = from, i = 0; d <= to && i < 40; d = addDays(d, 1), i++) if (fullDay(d)) l.push(d); return l; };

/* ------------------------------------------------------------------------------------------------ what each kind is worth, and how often it may come back */
// base = how much it matters on its own   every = days before the same unchanged thing is said again   lead = how many days before (he can ask for more)
export const KINDS = {
  clock: { base: 40, every: 1, lead: 2, name: 'the 7-day clocks' }, pc: { base: 25, every: 1, lead: 1, name: 'the PC being quiet' }, payout: { base: 40, every: 3, lead: 0, name: 'payouts' }, passed: { base: 40, every: 3, lead: 0, name: 'passed accounts' },
  room: { base: 35, every: 2, lead: 0, name: 'accounts close to their limit' }, bill: { base: 30, every: 1, lead: 2, name: 'bills' }, soon: { base: 45, every: 1, lead: 0, name: 'what starts soon' }, deadline: { base: 28, every: 1, lead: 1, name: 'deadlines' },
  promise: { base: 30, every: 1, lead: 1, name: 'promises' }, nodate: { base: 23, every: 4, lead: 0, name: 'promises without a day' }, client: { base: 27, every: 3, lead: 0, name: 'the first client' }, owed: { base: 18, every: 4, lead: 0, name: 'what people owe you' }, lead: { base: 26, every: 3, lead: 0, name: 'leads' }, waiting: { base: 16, every: 4, lead: 0, name: 'open answers' }, decide: { base: 24, every: 1, lead: 1, name: 'decisions' },
  date: { base: 22, every: 2, lead: 3, name: 'birthdays and dates' }, moved: { base: 14, every: 7, lead: 0, name: 'tasks you keep moving' }, data: { base: 20, every: 1, lead: 0, name: 'old data' }, streak: { base: 22, every: 7, lead: 0, name: 'losing streaks' }, pattern: { base: 12, every: 30, lead: 0, name: 'patterns in your trades' },
  habit: { base: 10, every: 4, lead: 0, name: 'habits' }, goal: { base: 8, every: 7, lead: 0, name: 'goals' }, usual: { base: 9, every: 6, lead: 0, name: 'what you usually do' }, hour: { base: 6, every: 30, lead: 0, name: 'your best hour' }, year: { base: 6, every: 300, lead: 0, name: 'a year ago' }, good: { base: 12, every: 400, lead: 0, name: 'good news' },
};
const TIP = new Set(['moved', 'pattern', 'habit', 'goal', 'usual', 'hour', 'year', 'good', 'waiting', 'owed']);
const press = (h) => (h == null ? 0 : h <= 6 ? 60 : h <= 24 ? 45 : h <= 48 ? 30 : h <= 96 ? 18 : h <= 168 ? 8 : 0);
export const rank = (x) => (KINDS[x.kind] || { base: 0 }).base + press(x.hours) + (x.usd ? Math.log10(1 + Math.abs(x.usd)) * 12 : 0) + (x.level === 'must' ? 60 : 0);

/* ------------------------------------------------------------------------------------------------ the eyes: each looks at one thing and gives [] or a line */
const EYES = {
  /* the 7-day clock of the accounts, and the PC that has to be on for it */
  clock(D, L) {
    const c = arr(D.clock).filter((x) => okDay(x.date) && x.date >= D.et && arr(x.names).length)[0]; if (!c) return [];
    const days = marketDays(D.et, c.date).filter((d) => d !== D.et || D.etMin < 915), last = days[days.length - 1], left = between(D.et, c.date), quiet = D.pcHeard != null && D.now - D.pcHeard > 12 * 36e5;
    const now = !last ? 0 : between(D.et, last), hours = last ? now * 24 + (885 - D.etMin) / 60 : 0; if (now > L + (quiet ? 1 : 0) && !(quiet && days.length <= 2)) return [];
    const who = c.names.length > 2 ? n1(c.names.length, 'account') : and(c.names), one = c.names.length === 1, paid = arr(c.names).reduce((a, n) => a + (num(obj(D.paid)[n]) || 0), 0), since = quiet ? `The PC has been silent since ${dayName(etOf(D.pcHeard).day)}.` : '';
    const must = now <= 1, when = !last ? 'There is no full market day left before it.' : last < c.date ? `The market is closed or closes early after ${dayName(last)}, so that is the last day that works.` : days.length > 1 && !must ? `${n1(days.length, 'market day')} left for it: ${and(days.map((d) => dayWord(d, D.et)))}.` : '';
    return [{ id: `clock:${c.date}`, sig: `${c.names.length}|${quiet ? 'q' : 'on'}|${must ? 'must' : ''}|${last || ''}`, usd: paid || 90 * c.names.length, hours, level: must ? 'must' : 'soon', private: false,
      text: `${cap(who)} ${one ? 'needs' : 'need'} a trade by ${dayWord(c.date, D.et)}${left > 1 ? '' : `, ${dayName(c.date)}`}.`, why: [since, when, paid ? `You paid ${usd(paid)} for ${one ? 'it' : 'them'}, and MFFU can close an account after 7 days without a trade.` : 'MFFU can close an account after 7 days without a trade.'].filter(Boolean).join(' '),
      do: !last ? 'Ask Claude today what can still be done.' : `Have the PC on ${last === D.et ? (D.etMin >= 885 ? 'now, 3:15 PM ET is the last moment' : 'by 2:45 PM ET today') : `by 2:45 PM ET ${days.length > 1 ? `${dayWord(days[0], D.et)}, or ${dayWord(last, D.et)} at the latest` : dayWord(last, D.et)}`}. The bot does the rest.`, ask: 'Which accounts need a trade?' }];
  },
  /* the PC is quiet and the strategies are supposed to run (the keep-alive case is in clock) */
  pc(D) {
    if (D.off || D.pcHeard == null || !fullDay(D.et) || D.etMin < 480 || D.etMin > 945) return []; const h = (D.now - D.pcHeard) / 36e5; if (h < 1 || h > 96) return [];      // after four days it is not news, he knows it is off
    return [{ id: 'pc', sig: dayName(etOf(D.pcHeard).day), hours: 4, level: 'soon', private: false, text: `The PC has not reported for ${h < 48 ? n1(Math.floor(h), 'hour') : n1(Math.floor(h / 24), 'day')}.`, why: 'Your bots only work while it is on.', do: 'Look at the PC when you can.', ask: 'Is the PC on?' }];
  },
  payout(D) {
    return arr(D.rows).filter((r) => r.funded && num(r.go) != null && num(r.bal) != null).flatMap((r) => { const age = num(r.t) != null && D.now - r.t > 36 * 36e5 ? ` The number is from ${dayName(etOf(r.t).day)}.` : '';
      if (r.go <= 0) return [{ id: `payout:${r.key}`, sig: 'open', usd: 250, hours: null, level: 'soon', private: false, text: `${r.name} is past its payout mark: ${usd(Math.round(r.bal))}.`, why: `The first payout opens at $1,350.${age}`, do: 'Ask Claude to check it, then request the $250 yourself at MFFU.', ask: `How close is ${r.name} to payout?` }];
      return r.go <= 200 ? [{ id: `payout:${r.key}`, sig: `near${Math.ceil(r.go / 50)}`, usd: 250, hours: null, level: 'soon', private: false, text: `${r.name} is ${usd(Math.ceil(r.go))} away from its first payout.`, why: `It shows ${usd(Math.round(r.bal))}, and the payout opens at $1,350.${age}`, do: '', ask: `How close is ${r.name} to payout?` }] : []; });
  },
  passed(D) { return arr(D.rows).filter((r) => !r.funded && num(r.go) != null && r.go <= 0).map((r) => ({ id: `passed:${r.key}`, sig: 'passed', usd: 500, hours: null, level: 'soon', private: false, text: `${r.name} has reached its profit target.`, why: `Its balance is ${usd(Math.round(r.bal))}.`, do: 'Check the pass on the MFFU site, then tell Claude.', ask: 'How are my accounts?' })); },
  room(D) {
    if (D.off) return []; return arr(D.rows).filter((r) => num(r.room) != null && num(r.max) && r.room > 0 && r.room / r.max <= 0.2).map((r) => ({ id: `room:${r.key}`, sig: String(Math.floor((r.room / r.max) * 10)), usd: num(obj(D.paid)[r.name]) || 90, hours: null, level: 'soon', private: false,
      text: `${r.name} has ${usd(Math.round(r.room))} of room left before MFFU closes it.`, why: `The full room is ${usd(r.max)}.`, do: 'Nothing to change by hand. Decide now what you do if it is lost: my advice is not to buy it again the same week.', ask: `Is ${r.name} in danger?` }));
  },
  /* bills against his payday (learned from what he told), else the day itself */
  bill(D, L) {
    const B = arr(D.bills).filter((b) => okDay(b.due) && num(b.amount) != null && between(D.today, b.due) >= -14), pay = okDay(D.payday) && D.payday > D.today ? D.payday : '';
    const late = B.filter((b) => b.due < D.today && !b.autopay), hot = B.filter((b) => b.due >= D.today && ((pay && b.due < pay && between(D.today, b.due) <= Math.max(5, L)) || (!b.autopay && between(D.today, b.due) <= L)) ).sort((a, b) => a.due.localeCompare(b.due)); const out = [];
    if (late.length) { const b = late[0]; out.push({ id: `bill:late:${low(b.name)}:${b.due}`, sig: 'late', usd: b.amount, hours: 0, level: 'soon', private: true, text: `${cap(b.name)}, ${usd(b.amount)}, was due ${dayWord(b.due, D.today)}.`, why: 'It is still open in your bills.', do: 'Pay it today, or mark it paid.', ask: 'What bills are due?' }); }
    if (hot.length) {
      const b = hot[0], all = hot.reduce((a, x) => a + x.amount, 0), k = between(D.today, b.due), before = pay && b.due < pay, one = hot.length === 1;
      out.push({ id: `bill:${b.due}:${hot.map((x) => low(x.name)).join(',')}`, sig: `${k <= 1 ? k : 'x'}`, usd: all, hours: k * 24 + Math.max(0, 17 - D.min / 60), level: k <= 0 && !b.autopay ? 'must' : 'soon', private: true,
        text: one ? `${cap(b.name)}, ${usd(b.amount)}, is due ${dayWord(b.due, D.today)}${before ? `, before your payday ${dayWord(pay, D.today) === 'tomorrow' ? 'tomorrow' : `on ${dayName(pay)}`}` : ''}.` : `${n1(hot.length, 'bill')}, ${usd(Math.round(all * 100) / 100)} together, ${hot.every((x) => x.due === b.due) ? `are due ${dayWord(b.due, D.today)}` : before && hot.every((x) => x.due < pay) ? `are due before your payday on ${dayName(pay)}` : 'are due soon'}.`,
        why: one ? (b.autopay ? 'It is on autopay, so the money has to be there.' : 'It is not on autopay.') : `First ${b.name}, ${usd(b.amount)}, ${dayWord(b.due, D.today)}.`, do: b.autopay ? 'Check that the account holds it.' : k <= 0 ? 'Pay it today.' : `Set ${one ? usd(b.amount) : usd(Math.round(all * 100) / 100)} aside now.`, ask: 'What bills are due?' });
    }
    return out;
  },
  /* something with a time in the next hour */
  soon(D) { return arr(D.events).filter((e) => e.day === D.today && !e.work && toMin(e.start) != null && toMin(e.start) - D.min > 0 && toMin(e.start) - D.min <= 60).slice(0, 1).map((e) => { const m = toMin(e.start) - D.min; return { id: `soon:${low(e.title)}:${e.day}:${e.start}`, sig: e.start, hours: m / 60, level: 'soon', private: true, text: `${cap(cut(e.title))} is at ${clockOf(toMin(e.start))}, in ${n1(m, 'minute')}.`, why: e.loc ? `Place: ${cut(e.loc, 60)}.` : 'It is in your calendar.', do: '', ask: 'What is left today?' }; }); },
  deadline(D, L) {
    const T = arr(D.tasks).filter((t) => !t.done && okDay(t.due) && !t.time && !t.block && !t.recur && t.status !== 'someday' && t.status !== 'waiting' && between(D.today, t.due) >= 1 && between(D.today, t.due) <= L).sort((a, b) => a.due.localeCompare(b.due) || (a.prio || 9) - (b.prio || 9)); if (!T.length) return [];
    const same = T.filter((t) => t.due === T[0].due), t = same[0], w = dayWord(t.due, D.today), need = num(t.est) || 30, slot = arr(D.freeToday).find(([a, b]) => b - Math.max(a, D.min + 10) >= need), at = slot ? Math.ceil(Math.max(slot[0], D.min + 10) / 15) * 15 : null, s2 = arr(D.freeTomorrow).find(([a, b]) => b - a >= need), fits = at != null && at + need <= slot[1];
    return [{ id: `deadline:${same.map((x) => x.id).join(',')}:${t.due}`, sig: t.due, hours: between(D.today, t.due) * 24 + 17 - D.min / 60, level: 'soon', private: true, text: same.length === 1 ? `"${cut(t.text)}" is due ${w} and has no time in your day yet.` : `${n1(same.length, 'thing')} due ${w} have no time yet, first "${cut(t.text)}".`,
      why: num(t.est) ? `You said it takes ${n1(t.est, 'minute')}.` : 'I count half an hour for it.', do: fits ? `Do it today at ${clockOf(at)}. You are free then.` : s2 ? `Do it ${dayWord(addDays(D.today, 1), D.today)} at ${clockOf(s2[0])}. Today is full.` : 'Today and tomorrow are full. Move something, or say no to it.', ask: `Plan ${w === 'tomorrow' ? 'tomorrow' : 'my day'}` }];
  },
  promise(D, L) {
    return arr(D.promises).filter((p) => p.dir !== 'in' && !p.done && okDay(p.due) && between(D.today, p.due) <= L && between(D.today, p.due) >= -14).sort((a, b) => a.due.localeCompare(b.due)).slice(0, 2).map((p) => { const k = between(D.today, p.due), s = cut(p.text, 90).replace(/[.!?]+$/, '');
      return { id: `promise:${p.id}`, sig: k < 0 ? 'late' : String(k), hours: Math.max(0, k * 24 + 17 - D.min / 60), level: 'soon', private: true, text: `${cap(mirror(s))}. ${k < 0 ? `That was for ${dayWord(p.due, D.today)}` : `That is ${dayWord(p.due, D.today)}`}.`, why: p.t ? `You told me ${dayWord(localDay(p.t), D.today)}.` : 'You told me.', do: k < 0 ? 'Do it today, or tell them a new day.' : 'Do it, then say "I kept my promise".', ask: 'What did I promise?' }; });
  },
  /* what he promised and gave no day: once it is a day old, then every fourth day, the oldest first */
  nodate(D) {
    const O = arr(D.promises).filter((p) => p.dir !== 'in' && !p.done && !okDay(p.due) && num(p.t) && between(localDay(p.t), D.today) >= 1 && between(localDay(p.t), D.today) <= 60).sort((a, b) => a.t - b.t), p = O[0]; if (!p) return []; const k = between(localDay(p.t), D.today), who = /^[A-Z]/.test(p.who || '') ? p.who : p.who ? `the ${p.who}`.replace(/^the (my|the) /, '$1 ') : '';
    return [{ id: `nodate:${p.id}`, sig: 'open', hours: null, level: 'soon', private: true, text: `${cap(mirror(cut(p.text, 90).replace(/[.!?]+$/, '')))}. It has no day yet.`, why: `You told me ${k === 1 ? 'yesterday' : `${k} days ago`}.${O.length > 1 ? ` ${n1(O.length - 1, 'more', 'more')} like that.` : ''}`, do: who ? `Give it one: say "the promise to ${who} is for Friday".` : 'Give it a day, or do it now.', ask: 'What did I promise?' }];
  },
  /* no client yet, and three days without a step that this device can see. One step is the whole answer */
  client(D) {
    const c = obj(D.client); if (c.has !== false || D.min < 480 || arr(D.leads).some((l) => okDay(l.won))) return []; const last = [c.step, ...arr(D.leads).map((l) => l.last)].filter((x) => okDay(x) && x <= D.today).sort().pop() || '', from = last || c.since; if (!okDay(from)) return []; const k = between(from, D.today); if (k < 3) return [];
    return [{ id: 'client:first', sig: from, hours: null, level: 'soon', private: true, text: last ? `${n1(k, 'day')} without a step toward your first client, as far as I can see.` : `In ${n1(k, 'day')} I have not seen one step toward your first client.`, why: c.asked ? `${n1(c.asked, 'business was', 'businesses were')} asked so far. Nobody pays before somebody is asked.` : 'Nobody was asked yet, and nobody pays before somebody is asked.', do: 'One message to one shop today is enough. I write it, you send it.', ask: 'write the first email to one business' }];
  },
  owed(D) { return arr(D.promises).filter((p) => p.dir === 'in' && !p.done && okDay(p.due) && between(D.today, p.due) <= -1 && between(D.today, p.due) >= -30).slice(0, 1).map((p) => ({ id: `owed:${p.id}`, sig: 'late', hours: null, level: 'soon', private: true, text: `${cap(mirror(cut(p.text, 90).replace(/[.!?]+$/, '')))}. That was for ${dayWord(p.due, D.today)}.`, why: 'You have not told me that it came.', do: `Ask ${p.who || 'them'} today.`, ask: 'Who owes me?' })); },
  /* the agency: a callback that is due, then the ones who heard nothing for three days */
  lead(D) {
    const O = arr(D.leads).filter((l) => l.name && l.open !== false), cb = O.filter((l) => okDay(l.callback) && l.callback <= D.today).sort((a, b) => (b.usd || 0) - (a.usd || 0)), cold = O.filter((l) => !l.callback && okDay(l.last) && between(l.last, D.today) >= 3 && between(l.last, D.today) <= 30).sort((a, b) => (b.usd || 0) - (a.usd || 0)), l = cb[0] || cold[0]; if (!l) return [];
    const more = (cb.length ? cb : cold).length - 1, d = between(l.last || D.today, D.today); return [{ id: `lead:${low(l.name)}`, sig: cb.length ? l.callback : l.last, usd: num(l.usd) || 0, hours: cb.length ? 12 : 48, level: 'soon', private: true, text: cb.length ? `${l.name} is waiting for your call${l.callback < D.today ? `, since ${dayWord(l.callback, D.today)}` : ' today'}.` : `${l.name} has heard nothing from you for ${n1(d, 'day')}.`,
      why: `${l.usd ? `Worth ${usd(l.usd)} in the first year if they say yes.` : 'It is in your agency list.'}${more > 0 ? ` ${n1(more, 'more', 'more')} like that.` : ''}`, do: cb.length ? 'Call them first, before anything else for the agency.' : 'One short message today.', ask: 'Which leads need me?' }];
  },
  waiting(D) { return arr(D.waiting).filter((w) => !w.done && ((okDay(w.due) && w.due < D.today) || (okDay(w.since) && between(w.since, D.today) >= 4))).sort((a, b) => String(a.since).localeCompare(String(b.since))).slice(0, 1).map((w) => ({ id: `waiting:${w.id || low(w.text)}`, sig: w.due || w.since, hours: null, level: 'tip', private: true, text: `You are still waiting on ${w.who ? `${w.who} for ` : ''}"${cut(w.text)}".`, why: okDay(w.since) ? `${n1(between(w.since, D.today), 'day')} now.` : `It was for ${dayWord(w.due, D.today)}.`, do: 'Ask once more, or let it go.', ask: 'What am I waiting on?' })); },
  decide(D, L) { return arr(D.decide).filter((x) => x.text && okDay(x.until) && x.until >= D.today && between(D.today, x.until) <= L).slice(0, 1).map((x) => ({ id: `decide:${x.id || low(x.text)}`, sig: x.until, hours: between(D.today, x.until) * 24 + 12, level: 'soon', private: false, text: `A decision waits on you until ${dayWord(x.until, D.today)}: ${cut(x.text, 90).replace(/[.?]+$/, '')}.`, why: 'Nothing changes until you say yes or no.', do: 'Yes, no or later. One word is enough.', ask: 'What should I decide?' })); },
  date(D, L) { return arr(D.dates).map((x) => ({ ...x, on: nextOf(x, D.today) })).filter((x) => x.on && between(D.today, x.on) >= 0 && between(D.today, x.on) <= L).sort((a, b) => a.on.localeCompare(b.on)).slice(0, 1).map((x) => { const b = /birthday|bday/i.test(`${x.name} ${x.kind || ''}`), k = between(D.today, x.on); return { id: `date:${low(x.name)}:${x.on}`, sig: k <= 1 ? String(k) : 'x', hours: k * 24 + 12, level: 'soon', private: true, text: `${cap(cut(x.name, 60))}${b && !/birthday|bday/i.test(x.name) ? `'s birthday` : ''} is ${dayWord(x.on, D.today)}${k > 1 ? `, ${dayName(x.on)}` : ''}.`, why: x.told ? 'You told me the day.' : 'It is in your dates.', do: b ? (k === 0 ? 'Call them.' : 'A card or a small thing, bought today, is enough.') : '', ask: 'What dates are coming up?' }; }); },
  moved(D) { return arr(D.tasks).filter((t) => !t.done && t.status !== 'someday' && !t.recur).map((t) => ({ t, n: arr(t.history).filter((h) => h && h.a === 'moved').length })).filter((x) => x.n >= 3).sort((a, b) => b.n - a.n).slice(0, 1).map(({ t, n }) => ({ id: `moved:${t.id}`, sig: String(n), hours: null, level: 'tip', private: true, text: `You have moved "${cut(t.text)}" ${n} times.`, why: 'A thing that moves that often is too big, or it does not matter.', do: 'Give it 15 minutes first thing tomorrow, or drop it.', ask: 'What do I keep putting off?' })); },
  /* a price that cannot be right, or old numbers while the market is open and the bots are on */
  data(D) {
    const p = obj(D.price); if (num(p.v) && num(p.prev) && Math.abs(p.v / p.prev - 1) > 0.07) return [{ id: 'data:jump', sig: String(Math.round(p.v)), hours: null, level: 'soon', private: false, text: `The NQ price in my files looks wrong: ${Math.round(p.v).toLocaleString('en-US')} after ${Math.round(p.prev).toLocaleString('en-US')}.`, why: `That is ${Math.abs(Math.round((p.v / p.prev - 1) * 100))} percent between two reports.`, do: 'Look at your own chart before you believe any level from me today.', ask: 'What is NQ doing?' }];
    if (D.off || !fullDay(D.et) || D.etMin < 600 || D.etMin > 945 || num(p.t) == null) return []; const h = (D.now - p.t) / 36e5; return h > 20 ? [{ id: 'data:old', sig: etOf(p.t).day, hours: null, level: 'soon', private: false, text: `My last NQ price is from ${dayName(etOf(p.t).day)}.`, why: 'The PC sends it, and it has not.', do: 'Use your own chart today.', ask: 'Is the PC on?' }] : [];
  },
  /* his own real trades only, with the count behind every word */
  streak(D) {
    const T = real(D); if (T.length < 4) return []; let n = 0, sum = 0; for (let i = T.length - 1; i >= 0 && T[i].usd < 0; i--) { n++; sum += T[i].usd; } if (n < 4 || D.now - T[T.length - 1].t > 4 * 864e5) return []; const lost = T.filter((x) => x.usd < 0).length;
    return [{ id: 'streak', sig: String(n), usd: Math.abs(sum), hours: null, level: 'soon', private: false, text: `The last ${n} trades lost, ${usd(Math.round(sum))} together.`, why: `${n} in a row out of ${T.length}, and ${lost} of the ${T.length} lost in all. That can be plain chance.`, do: 'Change nothing today. Ask me if it is outside what the tests showed.', ask: 'Is this losing streak normal?' }];
  },
  pattern(D) {
    const T = real(D), n = T.length; if (n < 30) return []; const mean = (l) => l.reduce((a, x) => a + x.usd, 0) / l.length, vr = (l) => { const m = mean(l); return l.reduce((a, x) => a + (x.usd - m) ** 2, 0) / (l.length - 1); }, G = {};
    for (const x of T) { const e = etOf(x.t); (G[`on ${WDL[dow(e.day)]}s`] = G[`on ${WDL[dow(e.day)]}s`] || []).push(x); const h = Math.floor(e.min / 120) * 2, k = `between ${clockOf(h * 60)} and ${clockOf(h * 60 + 120)}`; (G[k] = G[k] || []).push(x); if (x.side) { const s = /^(?:s|short|sell)/i.test(x.side) ? 'on shorts' : 'on longs'; (G[s] = G[s] || []).push(x); } }
    // many groups are looked at, so one has to be far out (3.3 standard errors) before it is a word at all
    const hit = Object.entries(G).filter(([, l]) => l.length >= 10 && n - l.length >= 10).map(([k, l]) => { const r = T.filter((x) => !l.includes(x)), se = Math.sqrt(vr(l) / l.length + vr(r) / r.length); return { k, l, z: se ? (mean(l) - mean(r)) / se : 0, m: mean(l), r: mean(r) }; }).filter((x) => x.z <= -3.3 && x.m < 0).sort((a, b) => a.z - b.z)[0];
    return hit ? [{ id: `pattern:${hit.k}`, sig: String(Math.floor(hit.l.length / 10)), usd: Math.abs(hit.m * hit.l.length), hours: null, level: 'tip', private: false, text: `Your trades ${hit.k} lose ${usd(Math.round(Math.abs(hit.m)))} on average, the others ${hit.r >= 0 ? 'make' : 'lose'} ${usd(Math.round(Math.abs(hit.r)))}.`, why: `${hit.l.length} trades against ${n - hit.l.length}. Enough to test, not enough to act on.`, do: 'Ask Claude to test it on the old years first.', ask: 'Show me my trades' }] : [];
  },
  habit(D) { if (D.min < 1020) return []; return arr(D.habits).filter((h) => !h.today && h.per === 'day' && h.missedY && h.days14 >= 7).sort((a, b) => b.days14 - a.days14).slice(0, 1).map((h) => ({ id: `habit:${h.id}`, sig: D.today, hours: null, level: 'tip', private: true, text: `${cap(cut(h.name, 50))} was missed yesterday and is still open today.`, why: `You did it on ${h.days14} of the last 14 days. One miss is nothing, two is how it ends.`, do: 'Do the smallest version of it tonight.', ask: 'How are my habits?' })); },
  goal(D) { if (D.min < 540) return []; return arr(D.goals).filter((g) => !g.done && !g.next && okDay(D.today)).sort((a, b) => (a.deadline || '9999').localeCompare(b.deadline || '9999')).slice(0, 1).map((g) => ({ id: `goal:${g.id}`, sig: 'none', hours: null, level: 'tip', private: true, text: `Your goal "${cut(g.title)}" has no next step.`, why: okDay(g.deadline) ? `The deadline is ${dayName(g.deadline)}, ${n1(Math.max(0, between(D.today, g.deadline)), 'day')} away.` : 'A goal without a step stays a wish.', do: 'What is the first thing, 15 minutes or less?', ask: 'What are my goals?' })); },
  /* "you usually do this on Thursdays": the same words finished on the same weekday in three of the last four weeks, and nothing planned today */
  usual(D) {
    if (D.min < 600) return []; const M = {}, w = dow(D.today); for (const t of arr(D.tasks)) if (t.done && t.doneAt && !t.recur) { const d = localDay(t.doneAt), k = between(d, D.today); if (k > 0 && k <= 28 && dow(d) === w) (M[low(t.text)] = M[low(t.text)] || { text: t.text, days: new Set() }).days.add(d); }
    const hit = Object.entries(M).filter(([k, x]) => x.days.size >= 3 && !arr(D.tasks).some((t) => low(t.text) === k && ((!t.done) || (t.doneAt && localDay(t.doneAt) === D.today)))).sort((a, b) => b[1].days.size - a[1].days.size)[0]; if (!hit) return [];
    return [{ id: `usual:${hit[0]}`, sig: D.today, hours: null, level: 'tip', private: true, text: `You usually do "${cut(hit[1].text)}" on ${WDL[w]}s, and it is not on today's list.`, why: `${hit[1].days.size} of the last 4 ${WDL[w]}s.`, do: `Say "add ${cut(hit[1].text, 50)} today" and it is there.`, ask: 'What is left today?' }];
  },
  hour(D) {
    const T = arr(D.tasks).filter((t) => t.done && t.doneAt && D.now - t.doneAt < 60 * 864e5 && D.now >= t.doneAt); if (T.length < 25) return []; const H = Array(24).fill(0); for (const t of T) H[new Date(t.doneAt).getHours()]++; let b = 0; for (let h = 1; h < 23; h++) if (H[h] + H[h + 1] > H[b] + H[b + 1]) b = h; const n = H[b] + H[b + 1]; if (n / T.length < 0.35) return [];
    return [{ id: 'hour', sig: String(b), hours: null, level: 'tip', private: true, text: `You get the most done between ${clockOf(b * 60)} and ${clockOf(((b + 2) % 24) * 60)}.`, why: `${n} of your last ${T.length} finished tasks fell in those two hours.`, do: 'Put the hardest thing of tomorrow there.', ask: 'Plan tomorrow' }];
  },
  year(D) { const d = `${+D.today.slice(0, 4) - 1}${D.today.slice(4)}`, w = arr(D.past).filter((x) => x.text && x.day === d)[0]; return w ? [{ id: `year:${low(w.text).slice(0, 40)}`, sig: d, hours: null, level: 'good', private: true, text: `A year ago today: ${cap(mirror(cut(w.text, 100))).replace(/[.!?]+$/, '')}.`, why: w.kind === 'decision' ? 'You told me you decided it then.' : 'It is in your own notes.', do: '', ask: 'What did I get done this year?' }] : []; },
  good(D) {
    const y = addDays(D.today, -1), new2 = (d) => d === D.today || d === y, out = []; for (const g of arr(D.goals)) if (g.done && new2(g.doneDay)) out.push({ id: `good:goal:${g.id}`, text: `You reached your goal "${cut(g.title)}".`, why: 'Take a minute for it before the next one.' });
    for (const l of arr(D.leads)) if (l.won && new2(l.won)) out.push({ id: `good:lead:${low(l.name)}`, usd: num(l.usd) || 0, text: `${l.name} said yes.`, why: l.usd ? `Worth ${usd(l.usd)} in the first year.` : 'That is a client.' });
    for (const h of arr(D.habits)) if ([7, 14, 30, 50, 100, 200, 365].includes(h.streak) && h.per === 'day' && h.today && h.clean) out.push({ id: `good:habit:${h.id}:${h.streak}`, text: `${cap(cut(h.name, 50))}: ${h.streak} days in a row.`, why: 'Counted from your own ticks.' });
    for (const t of arr(D.tasks)) if (t.done && t.doneAt && new2(localDay(t.doneAt)) && arr(t.history).filter((h) => h && h.a === 'moved').length >= 3) out.push({ id: `good:task:${t.id}`, text: `"${cut(t.text)}" is done, after ${arr(t.history).filter((h) => h.a === 'moved').length} moves.`, why: 'That one was hard to start.' });
    return out.slice(0, 1).map((x) => ({ sig: 'x', hours: null, level: 'good', private: true, do: '', ask: 'What did I get done?', ...x }));
  },
};
const real = (D) => arr(D.trades).filter((x) => x && (x.src === 'real' || x.src === 'live') && num(x.usd) != null && num(x.t) != null && x.t <= D.now && !HIDE.test(`${x.strategy || ''} ${x.name || ''}`)).sort((a, b) => a.t - b.t);
export const localDay = (ms) => { const d = new Date(ms); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; };
let F = null; export const etOf = (ms) => { const p = {}; (F = F || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })).formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; }); return { day: `${p.year}-${p.month}-${p.day}`, min: +p.hour * 60 + +p.minute }; };
/** his words back to him: "I promised Dana" -> "you promised Dana" (recall.js has the same; kept here so this file stands alone) */
export const mirror = (s) => String(s || '').replace(/\bI am\b|\bI'm\b/gi, 'you are').replace(/\bI was\b/gi, 'you were').replace(/\bI've\b/gi, 'you have').replace(/\bI'd\b/gi, 'you would').replace(/\bI'll\b/gi, 'you will').replace(/\bI\b/g, 'you').replace(/\bmyself\b/gi, 'yourself').replace(/\bmy\b/gi, 'your').replace(/\bme\b/gi, 'you').replace(/^we\b/i, 'you').replace(/\bour\b/gi, 'your');
/** "I'm flying to Lisbon on Friday", with its day */
const trip = (x) => { const m = okDay(x.due) && /^I(?:'m| am) (?:going|flying|travell?ing|heading|driving|taking a trip)(?: on \w+)? to ([A-Z\u00c0-\u024f][\w\u00c0-\u024f'-]+(?: [A-Z\u00c0-\u024f][\w\u00c0-\u024f'-]+){0,2})/.exec(x.text); return m ? { to: m[1], date: x.due } : null; };
const nextOf = (x, today) => { if (!okDay(x.date)) return ''; if (!x.yearly) return x.date; for (const y of [+today.slice(0, 4), +today.slice(0, 4) + 1]) { let d = `${y}${x.date.slice(4)}`; if (d.endsWith('-02-29') && new Date(Date.UTC(y, 1, 29)).getUTCMonth() !== 1) d = `${y}-02-28`; if (d >= today) return d; } return ''; };

/* ------------------------------------------------------------------------------------------------ the three */
/** what is worth saying now. S = { said, mute, later, lead, day } (createNotice keeps it), opt.all = also what he heard already */
export function notice(D, S0, opt) {
  const S = obj(S0), all = !!(opt && opt.all), max = Math.min(3, (opt && opt.max) || 3), out = []; if (!isObj(D) || !okDay(D.today) || num(D.now) == null) return [];
  const night = D.min < 390 || D.min >= 1350, busy = !!D.atWork;
  for (const k of Object.keys(EYES)) {
    if (!all && (obj(S.mute)[k] || (k === 'nodate' && obj(S.mute).promise))) continue; let l = []; try { l = EYES[k](D, KINDS[k].lead + Math.min(5, num(obj(S.lead)[k]) || 0)) || []; } catch (_) { l = []; }
    for (const x0 of l) {
      const x = { usd: 0, ...x0, kind: k, text: safe(x0.text), why: safe(x0.why), do: safe(x0.do) }; if (!x.text || HIDE.test(`${x.text} ${x.why} ${x.do}`)) continue;
      if (!all) {
        if (okDay(obj(S.later)[x.id]) && obj(S.later)[x.id] > D.today) continue; const h = obj(S.said)[x.id]; if (h && h.sig === x.sig && okDay(h.d) && between(h.d, D.today) < KINDS[k].every) continue;
        if ((night || busy) && x.level !== 'must' && !(busy && !night && x.hours != null && x.hours <= 24)) continue; if (obj(S.day).d === D.today && (obj(S.day).n || 0) >= 5 && x.level !== 'must') continue;
      }
      out.push({ ...x, score: rank(x) });
    }
  }
  out.sort((a, b) => b.score - a.score || a.id.localeCompare(b.id)); const pick = []; let tips = 0;
  for (const x of out) { if (pick.length >= max) break; if (x.level === 'tip' || x.level === 'good' || TIP.has(x.kind)) { if (tips >= (all ? 2 : 1)) continue; tips++; } pick.push(x); }
  return pick;
}
/** the same thing as one breath of speech */
export const sayOf = (x) => [x.text, x.level === 'must' || x.kind === 'soon' || x.level === 'good' ? '' : sentences(x.why)[0] || '', x.do].filter(Boolean).join(' ').replace(/"/g, '');

/* ------------------------------------------------------------------------------------------------ the data: everything that is already on this phone */
export const KEY = 'jarvis.notice.v1', FACTS = 'jarvis.facts.v1';
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
export function createNotice(o0) {
  const o = obj(o0), nowMs = () => { const t = typeof o.now === 'function' ? +o.now() : Date.now(); return Number.isFinite(t) ? t : Date.now(); };
  const store = () => { if (o.storage) return o.storage; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } }, rd = (k) => { try { return JSON.parse(store().getItem(k) || 'null'); } catch (_) { return null; } };
  const NOW = createNow({ get: o.get, now: nowMs, storage: o.storage, ...(o.live ? { live: o.live } : {}) }), PG = () => { try { return !o.get && window.JARVIS_SMART && window.JARVIS_SMART.now; } catch (_) { return null; } },      // the page has read the same files already
    get = o.get || ((p) => ((PG() && PG().get) || NOW.get)(p)), world = typeof o.world === 'function' ? o.world : () => (PG() || NOW).world();
  let C = null; const core = async () => { if (!C) C = await import('../renaissance/plancore.js?v=7'); return C; };
  const soft = async (p) => { try { return await p; } catch (_) { return null; } };

  async function data() {
    const t = nowMs(), d = new Date(t), today = localDay(t), min = d.getHours() * 60 + d.getMinutes(), et = etOf(t), D = { now: t, today, min, et: et.day, etMin: et.min }, tm = addDays(today, 1);
    const [P, W, trades, ledger, brief, dec, leads] = await Promise.all([soft(core()), soft(world()), soft(get('odeon/trades.json')), soft(get('nq/roi_ledger.json')), soft(get('nq/brief.json')), soft(get('business/decisions.json')), rd('agency.crm.v1') ? soft(get('agency/leads.json')) : null]);
    const w = obj(W); D.clock = arr(w.clock); D.rows = arr(w.rows).map((r) => ({ ...r, t: num(r.t) != null && r.t < 1e12 ? r.t * 1000 : r.t })); D.pcHeard = num(w.heard) != null ? (w.heard < 1e12 ? w.heard * 1000 : w.heard) : null; D.off = !!(w.isOff || w.paused); D.fresh = !!w.fresh; D.week = arr(w.week); D.news = arr(w.news); D.world = W;
    D.ledger = arr(obj(ledger).accounts); D.paid = {}; for (const a of D.ledger) D.paid[a.lane] = (num(a.usd) || 0) + arr(a.resets).reduce((x, r) => x + (num(obj(r).usd) || 0), 0); for (const [a, b] of [['Zlarior 50K', 'the 50K'], ['Rapid EOD 25K #2', 'Rapid #2'], ['Zlarior 25K #2', '25K #2']]) if (D.paid[a] != null) D.paid[b] = D.paid[a];
    for (const r of D.rows) if (r.key === 'atlas' && D.paid['ATLAS 25K'] != null) D.paid[r.name] = D.paid['ATLAS 25K'];
    D.trades = arr(obj(trades).trades).filter(isObj).map((x) => ({ src: x.src, usd: num(x.usd), side: x.side, t: num(obj(x.entry).t) != null ? (x.entry.t < 1e12 ? x.entry.t * 1000 : x.entry.t) : null, strategy: x.strategy || x.strat || '' }));
    const b = obj(brief), px = num(obj(b.market).last), to = /^(\d{4}-\d\d-\d\d) (\d\d:\d\d)$/.exec(String(obj(b.data).bars_to || '')); D.price = px ? { v: px, prev: num(obj(obj(b.market).prior_day).close), t: to && P ? P.etEpoch(to[1], to[2]) : null } : null;
    D.decide = arr(obj(dec).todo).filter((x) => isObj(x) && x.ask === true && x.what && okDay(x.until)).map((x) => ({ id: x.id, text: String(x.what), until: x.until }));
    if (P) {
      const st = P.normState(rd(P.KEY)), T = P.normTasks(rd(P.TASKS_KEY)); D.tasks = T; D.st = st; D.name = st.prefs.name || '';
      D.events = P.expand(st.events, today, addDays(today, 7)).filter((e) => !e.cont).map((e) => ({ day: e.occ, start: e.start, end: e.end, title: e.title, loc: e.loc || '', work: e.cal === 'work' || /^pws/.test(e.id) }));
      const G = obj(rd('ren.personal.google.events')); if (num(G.at) && t - G.at < 36e5 && G.at <= t + 6e4) for (const e of arr(G.events)) if (isObj(e) && typeof e.t === 'string' && typeof e.s === 'string') { const s = new Date(e.s), en = new Date(e.e), day = e.ad ? e.s.slice(0, 10) : isNaN(s) ? '' : localDay(+s), hm = (x) => `${pad(x.getHours())}:${pad(x.getMinutes())}`; if (okDay(day) && day >= today && day <= addDays(today, 7) && !D.events.some((x) => low(x.title) === low(e.t) && x.day === day)) D.events.push({ day, start: e.ad ? '' : hm(s), end: e.ad || isNaN(en) || localDay(+en) !== day ? '' : hm(en), title: e.t.slice(0, 100), loc: '', work: false }); }
      D.events.sort((a, b) => (a.day + (a.start || '00:00')).localeCompare(b.day + (b.start || '00:00')));
      const win = P.dayWindow(st.prefs); D.wake = win.wake; D.sleep = win.sleep; D.freeToday = P.freeSlots(P.busyOn(today, st, T), Math.max(win.wake, min), win.sleep); D.freeTomorrow = P.freeSlots(P.busyOn(tm, st, T), win.wake, win.sleep);
      const wk = (day) => D.events.filter((e) => e.day === day && e.work).map((e) => [P.toMin(e.start), P.toMin(e.end) || 1439]).concat(P.fixedOn(st.prefs.fixed, day).filter((f) => f.kind === 'work').map((f) => [f.s, f.e])).filter((x) => x[0] != null).sort((a, b) => a[0] - b[0]); D.shift = wk(today); D.shiftTomorrow = wk(tm); D.workDays = {}; for (let i = 0; i < 8; i++) D.workDays[addDays(today, i)] = wk(addDays(today, i)); D.atWork = D.shift.some(([a, b]) => min >= a && min < b);
      D.habits = st.habits.filter((h) => !h.archived).map((h) => { const s = P.habitStats(h, st.habitLog, today), last = s.hist.slice(-15, -1); let run = 0; for (let k = 0; k < 400; k++) { const x = addDays(today, -k); if (st.habitLog[x] && st.habitLog[x][h.id]) run++; else break; } return { id: h.id, name: h.name, per: h.per, today: s.today, missedY: s.missedY, streak: run, clean: run > 0, week: s.week, target: s.target, days14: last.filter((x) => x.on).length }; });
      D.goals = st.goals.filter((g) => !g.archived).map((g) => { const done = g.done === true, nx = g.next || (arr(g.milestones).find((m) => !m.done) || {}).text || (T.find((x) => x.goal === g.id && !x.done) || {}).text || ''; return { id: g.id, title: g.title, deadline: g.deadline, done, doneDay: okDay(g.doneDay) ? g.doneDay : num(g.doneAt) ? localDay(g.doneAt) : '', next: nx, pct: P.goalProgress(g, { tasks: T, goals: st.goals }).pct }; });
      D.waiting = st.waiting; D.wins = st.wins; D.past = st.wins.map((x) => ({ day: x.day, text: x.text, kind: 'win' }));
    }
    const per = rd('ren.personal.v1'); D.locked = !!(store() && (() => { try { return store().getItem('ren.personal.lock'); } catch (_) { return null; } })()); D.bills = arr(obj(per).bills).filter((x) => isObj(x) && okDay(x.due)).map((x) => ({ name: String(x.name || 'A bill').slice(0, 40), amount: num(x.amount) || 0, due: P ? nextBill(P, x, addDays(today, 0)) : x.due, autopay: x.autopay === true, every: x.every }));
    D.dates = arr(obj(per).dates).filter((x) => isObj(x) && okDay(x.date)).map((x) => ({ name: String(x.name).slice(0, 60), date: x.date, kind: x.kind, yearly: x.yearly === true || /birthday/i.test(`${x.kind} ${x.name}`) }));
    const M = arr(obj(rd('jarvis.memory.v1')).items).filter((x) => isObj(x) && x.text); D.memory = M; D.promises = M.filter((x) => x.kind === 'promise' && !x.done).map((x) => ({ id: x.id, text: shortDay(x), due: x.due, who: x.who || '', dir: x.dir || 'out', t: x.t }));
    for (const x of M) { if (x.kind === 'decision' && x.t) (D.past = arr(D.past)).push({ day: localDay(x.t), text: x.text, kind: 'decision' }); const bd = birthday(x.text); if (bd && !D.dates.some((y) => low(y.name).includes(low(bd.name)))) D.dates.push({ ...bd, kind: 'Birthday', yearly: true, told: true }); const tr = trip(x); if (tr && !D.dates.some((y) => y.date === tr.date && low(y.name).includes(low(tr.to)))) D.dates.push({ name: `Your trip to ${tr.to}`, date: tr.date, kind: 'Trip', yearly: false, told: true }); }
    // what he told in passing counts where the Planner says nothing: his work hours and his goals
    const job = workOf(M); if (job && P && !Object.values(D.workDays).some((l) => l.length)) { for (const d of Object.keys(D.workDays)) if (job.days.includes(dow(d))) D.workDays[d] = [[job.a, job.b]]; D.shift = D.workDays[today]; D.shiftTomorrow = D.workDays[tm] || []; D.atWork = D.shift.some(([a, b]) => min >= a && min < b); const off = (l, w) => l.flatMap(([a, b]) => (w.length ? [[a, Math.min(b, w[0][0])], [Math.max(a, w[0][1]), b]] : [[a, b]])).filter(([a, b]) => b - a >= 5); D.freeToday = off(D.freeToday, D.shift); D.freeTomorrow = off(D.freeTomorrow, D.shiftTomorrow); }
    // his own calendar too: an hour with a dentist in it is not free
    if (P) { const minus = (l, d) => D.events.filter((e) => e.day === d && !e.work && e.start).reduce((L, e) => { const p = P.toMin(e.start), q = e.end ? P.toMin(e.end) : 0, z = q > p ? q : p + 60; return L.flatMap(([x, y]) => (z <= x || p >= y ? [[x, y]] : [[x, p], [z, y]])).filter(([x, y]) => y - x >= 5); }, arr(l)); D.freeToday = minus(D.freeToday, today); D.freeTomorrow = minus(D.freeTomorrow, tm); }
    if (!arr(D.goals).some((g) => !g.done)) D.goals = arr(D.goals).concat(goalsOf(M)); D.payday = paydayOf(M, today); facts(D); D.leads = leadsOf(rd('agency.crm.v1'), leads); return D;
  }
  /** what the engine on this device knows (bills told by voice, his payday, the last step toward a client): read by renaissance/jarvis-notice.js, kept in this device's own storage */
  function facts(D) {
    const f = obj(rd(FACTS)); if (!okDay(f.day)) return; const P = { addMonths: (d, n, dom) => { const [y, m] = d.split('-').map(Number), x = new Date(Date.UTC(y, m - 1 + n, 1)), e = new Date(Date.UTC(x.getUTCFullYear(), x.getUTCMonth() + 1, 0)).getUTCDate(); return `${x.getUTCFullYear()}-${pad(x.getUTCMonth() + 1)}-${pad(Math.min(dom, e))}`; } };
    for (const b of arr(f.bills)) if (isObj(b) && okDay(b.due) && !D.bills.some((x) => low(x.name) === low(b.name))) D.bills.push({ name: cap(String(b.name || 'A bill').slice(0, 40)), amount: num(b.amount) || 0, due: nextBill(P, b, D.today), autopay: false, every: b.every });
    if (okDay(f.payday) && f.payday > D.today) D.payday = f.payday; D.client = { has: f.client === true, step: okDay(f.step) ? f.step : '', since: okDay(f.since) ? f.since : f.day, asked: num(f.asked) || 0 };
  }
  const state = () => { const s = obj(rd(KEY)); return { v: 1, said: obj(s.said), mute: obj(s.mute), later: obj(s.later), lead: obj(s.lead), day: obj(s.day), push: obj(s.push), last: obj(s.last), seen: num(s.seen) || 0 }; };
  function save(s) { const t = localDay(nowMs()); for (const k of Object.keys(s.said)) if (!okDay(s.said[k].d) || between(s.said[k].d, t) > 400) delete s.said[k]; for (const k of Object.keys(s.later)) if (!(s.later[k] > t)) delete s.later[k]; try { store().setItem(KEY, JSON.stringify(s)); return true; } catch (_) { return false; } }
  let last = [];
  async function look(opt) { const D = await data(), l = notice(D, state(), opt); if (!(opt && opt.peek)) last = l.length ? l : last; return l; }
  const kindOf = (id) => { const k = String(id || '').split(':')[0]; return KINDS[k] ? k : ''; };
  /** the answer of the engine's notice_facts, kept with the first day it was read */
  function learn(r) { if (!isObj(r) || !Array.isArray(r.bills)) return false; const o = obj(rd(FACTS)), t = localDay(nowMs()); try { store().setItem(FACTS, JSON.stringify({ day: t, since: okDay(o.since) ? o.since : t, bills: r.bills.slice(0, 60), payday: r.payday || '', step: r.step || '', client: r.client === true, asked: num(r.asked) || 0 })); return true; } catch (_) { return false; } }
  return {
    learn, data, look, state, get last() { return last; }, world: () => world(),
    shown(x) { const s = state(), t = localDay(nowMs()), y = isObj(x) ? x : last.find((z) => z.id === x); if (!y) return false; const had = s.said[y.id]; if (!(had && had.d === t && had.sig === y.sig)) s.day = { d: t, n: (s.day.d === t ? s.day.n || 0 : 0) + (y.level === 'must' ? 0 : 1) }; s.said[y.id] = { d: t, sig: y.sig }; s.last = { id: y.id, kind: y.kind, t: nowMs(), text: y.text, why: y.why, do: y.do }; return save(s); },
    later(id) { const s = state(); s.later[id] = addDays(localDay(nowMs()), 1); return save(s); },
    mute(k) { const s = state(), x = KINDS[k] ? k : kindOf(k); if (!x) return ''; s.mute[x] = localDay(nowMs()); return save(s) ? KINDS[x].name : ''; }, unmute(k) { const s = state(); if (k) delete s.mute[KINDS[k] ? k : kindOf(k)]; else s.mute = {}; return save(s); },
    earlier(k) { const s = state(), x = KINDS[k] ? k : kindOf(k); if (!x) return 0; s.lead[x] = Math.min(5, (num(s.lead[x]) || 0) + 1); save(s); return KINDS[x].lead + s.lead[x]; },
    settings() { const s = state(); return { muted: Object.keys(s.mute).filter((k) => KINDS[k]).map((k) => ({ kind: k, name: KINDS[k].name })), earlier: Object.keys(s.lead).filter((k) => KINDS[k]).map((k) => ({ kind: k, name: KINDS[k].name, days: KINDS[k].lead + s.lead[k] })) }; },
    mayTalk(ms) { const c = obj(rd('jarvis.alerts.v1')), d = new Date(num(ms) || nowMs()), m = d.getHours() * 60 + d.getMinutes(), q = obj(c.quiet), a = toMin(q.from) ?? 1320, b = toMin(q.to) ?? 420; if (c.voice === false || c.on === false) return false; return !(a > b ? m >= a || m < b : m >= a && m < b); },
    keep(k, v) { const s = state(); s[k] = v; return save(s); },
  };
}
function nextBill(P, b, t) { if (b.every === 'once' || !b.every) return b.due; let d = b.due, n = 0; while (d < t && n++ < 600) d = b.every === 'week' ? addDays(d, 7) : P.addMonths(d, b.every === 'year' ? 12 : 1, b.dom || +b.due.slice(8)); return d; }
const MO = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
/** "Dana's birthday is March 4" -> { name, date } */
export function birthday(text) { const m = /^(?:my )?([\w\u00c0-\u024f'’ -]{2,30}?)['’]?s? birthday (?:is|falls)(?: on)?(?: the)? ?(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})|(\d{1,2})(?:st|nd|rd|th)? (?:of )?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec))/i.exec(String(text || '')); if (!m || /^(?:my|your|his|her)$/i.test(m[1])) return null; const mo = MO.indexOf((m[2] || m[5]).toLowerCase()) + 1, d = +(m[3] || m[4]); return d >= 1 && d <= 31 ? { name: cap(m[1].trim().replace(/['’]$/, '')), date: `2000-${pad(mo)}-${pad(d)}` } : null; }
/** his next payday, out of what he told ("I get paid every other Friday", "payday is the 15th", "I get paid on January 8") -> 'YYYY-MM-DD' | '' */
export function paydayOf(items, today) {
  const l = arr(items).filter((x) => x && /\b(?:get paid|paid (?:every|on|bi)|pay ?day|pay ?check)\b/i.test(x.text || '')).sort((a, b) => (b.u || b.t || 0) - (a.u || a.t || 0)), x = l[0]; if (!x) return ''; const s = String(x.text).toLowerCase(), from = x.t ? localDay(x.t) : today; let m;
  const wd = WDL.findIndex((w) => new RegExp(`\\b${w.toLowerCase()}s?\\b`).test(s)), nextWd = (d) => { for (let i = 0; i < 7; i++) if (dow(addDays(d, i)) === wd) return addDays(d, i); return ''; };
  if (/\b(?:every other|every second|bi-?weekly|every two weeks|every 2 weeks)\b/.test(s)) { const a = okDay(x.due) ? x.due : ''; if (!a) return ''; let d = a; while (d <= today) d = addDays(d, 14); return d; }      // without one real date nobody knows which week
  if (wd >= 0) { if (/\b(?:every|weekly|each)\b|days\b/.test(s) || new RegExp(`\\bon ${WDL[wd].toLowerCase()}s\\b`).test(s)) return nextWd(addDays(today, 1)); const d = nextWd(addDays(from, 1)); return d > today ? d : ''; }
  const mid = (y, mo, k) => { const e = new Date(Date.UTC(y, mo, 0)).getUTCDate(); return `${y}-${pad(mo)}-${pad(Math.min(k, e))}`; }, nx = (ks) => { let [y, mo] = today.split('-').map(Number); for (let i = 0; i < 3; i++) { for (const k of ks) { const d = mid(y, mo, k); if (d > today) return d; } if (++mo > 12) { mo = 1; y++; } } return ''; };
  if ((m = new RegExp(`\\b(${MO.join('|')})[a-z]*\\.? (\\d{1,2})\\b`).exec(s))) { const y = +from.slice(0, 4), f = (k) => mid(k, MO.indexOf(m[1]) + 1, +m[2]); const d = f(y) >= from ? f(y) : f(y + 1); return d > today ? d : ''; }
  const ks = [...s.matchAll(/\b(\d{1,2})(?:st|nd|rd|th)\b/g)].map((y) => +y[1]).filter((k) => k >= 1 && k <= 31).sort((a, b) => a - b); if (ks.length) return nx(ks); if (/\b(?:last day|end) of (?:the|every|each) month\b/.test(s)) return nx([31]); if (/\bfirst of (?:the|every|each) month\b/.test(s)) return nx([1]); return '';
}
function shortDay(x) { return x.due ? String(x.text).replace(/\s+(?:by|on|before|until) (?:the )?(?:next )?(?:today|tonight|tomorrow|sunday|monday|tuesday|wednesday|thursday|friday|saturday|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:st|nd|rd|th)?|\d{1,2}(?:st|nd|rd|th))\b/i, '').replace(/\s+(?:today|tonight|tomorrow)\b/i, '') : x.text; }
const OPEN = new Set(['contacted', 'callback', 'interested', 'demo', 'proposal', 'meeting', 'sent']);
function leadsOf(crm, file) {
  const S = obj(obj(crm).leads), F0 = {}; for (const l of arr(obj(file).leads)) if (isObj(l)) F0[l.id] = l; const pk = {}; for (const p of arr(obj(file).packages)) if (isObj(p)) pk[p.id] = p;
  return Object.keys(S).map((id) => { const e = obj(S[id]), l = obj(F0[id]), p = pk[e.package || l.package], setup = num(e.price) ?? num(obj(p).setup), mo = num(e.monthly) ?? num(obj(p).monthly); return { name: String(l.name || '').slice(0, 60), callback: okDay(e.callback) ? e.callback : '', last: okDay(e.last_call) ? e.last_call : '', won: okDay(e.won) ? e.won : '', open: OPEN.has(e.stage), stage: e.stage || '', usd: setup != null ? setup + 12 * (mo || 0) : 0 }; }).filter((l) => l.name);
}
export default createNotice;
