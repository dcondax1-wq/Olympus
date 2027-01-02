// JARVIS WATCH (wave 12-26): he speaks first when it matters, and only then. The pack for morning, midday, evening, good night and the week; the
// deadlines; what changed since his last visit (never system noise); the ONE best next move with its $ reason. No key, no DOM, no outside host.
//
//   import { createWatchPack } from './watch.js';
//   const w = createWatchPack({ get?, now?, storage?, where?, planner?, getText? })      the same opts as the reach pack (chain.js makePacks)
//   w.match(text) -> bool      only its own questions     await w.ask(text) -> reply | null       w.defs / w.pick(text) / await w.run(name, args)
//   await w.speak(opt?) -> { key, kind, line, why, ask, label, say, voice, private } | null       the one thing worth saying unasked, now
//   w.shown(key)      it was on the screen (not said again until it is a step closer)       w.hush(key)  "Not now": quiet about that kind of thing for today (only the last 3 hours of a last day still speak)
//   await w.visit()   call when JARVIS opens: remembers the numbers he saw, so "what changed" compares with his last visit
//   reply: { text, say, intent: 'w_*', from, links, follow, private?, visual? }
//
// Where the words come from: jarvis/now.js world() (accounts, plan, pause, 7-day clocks, news), business/decisions.json, business/accounts.json (what an
// eval costs), nq/week_review.json, nq/hubs/research.json, and this phone's Planner, Personal bills and reminders (READ only; a reply that quotes them is
// private: true). No file = the line is left out, never guessed. Every date is read, none is written here.
// Not a nag: at most 3 unasked lines a day, one per step of a deadline (2 days, tomorrow, today, last 3 hours), nothing from 10 PM to 7 AM.
// It never tells him to arm, start, size or place: every line goes through now.js safe().
// Kept on this phone: 'jarvis.watch.v1' (8 daily pictures of his account numbers, what was said, what he waved away). No Planner words in it.
// Plain ES2020, no regex lookbehind. Test: tests/test_w26_j-watch.mjs.

import { createNow, safe, needs, dayName, etDay, askTodos, sentences, oddsOf, CLICK, botStart } from './now.js?v=13';

export const KEY = 'jarvis.watch.v1', MAX_A_DAY = 3, QUIET = [22, 7];
const SITE = (() => { try { return new URL('../', import.meta.url).href; } catch (_) { return '/'; } })();
const HIDDEN = new RegExp('bl' + 'itz', 'i');
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), obj = (x) => (isObj(x) ? x : {}), arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const usd = (v, sign) => { const a = Math.round(Math.abs(v)); return (v < 0 && a ? '-' : sign && a ? '+' : '') + '$' + a.toLocaleString('en-US'); };      // account dollars: whole, as everywhere else in JARVIS
const cents = (v, sign) => { const a = Math.abs(v), t = '$' + (Math.abs(a - Math.round(a)) < 0.005 || a >= 1000 ? Math.round(a).toLocaleString('en-US') : a.toFixed(2)); return (v < 0 && a >= 0.5 ? '-' : sign && a >= 0.5 ? '+' : '') + t; };
const one = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`, dot = (s) => (/[.!?…]$/.test(s) ? s : s + '.'), cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s), uncap = (s) => (/^[A-Z][a-z]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s);
const and = (l) => (l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0] || '');
const str = (x, n) => String(x == null ? '' : x).replace(/\s+/g, ' ').trim().slice(0, n || 300);
/** whole words only, never cut in the middle */
export const clip = (t, n) => { t = str(t, 400).replace(/[.]$/, ''); if (t.length <= n) return t; const s = t.slice(0, n), i = s.lastIndexOf(' '); return (i > n * 0.5 ? s.slice(0, i) : s).replace(/[,;:.\s]+$/, '') + '…'; };
const addDays = (d, n) => { const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
const gap = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const isDay = (d) => /^\d{4}-\d\d-\d\d$/.test(String(d || ''));
const hm12 = (s) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(s || '')); return m ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? 'AM' : 'PM'}` : ''; };
const hm24 = (s) => { const m = /(\d{1,2}):(\d\d) ([AP])M/.exec(String(s || '')); return m ? `${String(+m[1] % 12 + (m[3] === 'P' ? 12 : 0)).padStart(2, '0')}:${m[2]}` : ''; };
const etHm = (ms) => new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(ms));
const news = (t) => str(t, 80).replace(/\s*\(.*\)\s*$/, '').replace(/^FOMC minutes/, 'Fed minutes');
const WD = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];

/* ------------------------------------------------------------------------------------------------ is it his question for me? */
const N = (q) => ' ' + String(q || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9$&/ -]+/g, ' ').replace(/\b(hey|ok|okay|yo|so|please|pls|jarvis|man|bro|sir|buddy)\b/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
const NOTMINE = / (kalshi|bets?|money machines?|crypto|research|tested|ideas?|agency|clients?|leads?|e-?mails?|inbox|spanish|translate|french|mean|movie|cook|page|dashboard|screen|hub|claude|versions?|rules?|weather|market|nq|nasdaq|price|chart|stock|atlas|zlarior|rapids?|50k|25k|bots?|remind|open|copy|share|send|sleep|song|joke|payouts?|deals?|obsidian|vault|notes?) /;
const WHEN0 = '(since .{2,30}|today|yesterday|overnight|last night|this week|lately|recently|while i was (gone|away|out|asleep|sleeping|at work))';
/** -> 'that' (a named day) | 'morning' | 'midday' | 'evening' | 'night' | 'week' | 'day' | 'next' | 'changed' | 'due' | '' */
export function kindOf(text) {
  const raw = String(text || ''); if (raw.length > 110) return ''; const q = N(raw), t = q.trim(); if (!t) return '';
  if (/^(good ?night|gn|night night|nighty night|im (going|off|heading) to (bed|sleep)|going to (bed|sleep)|time for bed|(im )?(done|finished) for (today|the day|tonight)|calling it a (day|night))( now| then| everyone)?$/.test(t)) return 'night';
  if (/^(good ?morning|gm|morning|rise and shine|im (up|awake)|just woke up)$/.test(t)) return 'morning';
  if (/^good ?(evening|afternoon)$/.test(t)) return /evening/.test(t) ? 'evening' : 'midday';
  if (NOTMINE.test(q) || /^(can you |will you )?(add|move|mark|delete|set|write|put|remember)\b/.test(t)) return '';
  if (/\b(in the news|with the news|in the world|to the market|to nq)\b/.test(t)) return '';      // the news and the market have their own answers
  if (/^(whats|what is|what|what has|what have|whatve|has|did|show me what|tell me what)? ?(anything|something)? ?(has |have |is )?(new|changed?|changes|different|happened?)( here| on olympus| for me| with me| in olympus)?( .*)?$/.test(t) && new RegExp(`^(whats|what|did|has|tell|show|anything|is) `).test(t) && (new RegExp(` ${WHEN0} $`).test(q) || /^(whats|what is|anything) (new|different|changed)( here| for me)?$/.test(t) || /^what (has )?changed$/.test(t))) return 'changed';
  if (/ (jan(uary)?|feb(ruary)?|march|april|june?|july?|aug(ust)?|sept?(ember)?|oct(ober)?|nov(ember)?|dec(ember)?) \d| \d{1,2}(st|nd|rd|th) /.test(q)) return '';      // a date in the past has its own answer (the trade log), not "since yesterday"
  if (/^(what did i miss|did i miss (anything|something)|what have i missed|catch me up|get me up to speed|bring me up to speed|fill me in|what happened)( .*)?$/.test(t) && (t.split(' ').length <= 5 || new RegExp(` ${WHEN0} $`).test(q))) return t === 'what happened' ? '' : 'changed';
  if (/\b(weekly|week|weeks)\b/.test(t) && (/\b(brief|briefing|review|recap|wrap ?up|summary|summarize|rundown|report|sum up)\b/.test(t) || /^how (was|did) (my|the|this|last) week( go)?$/.test(t))) return 'week';
  if (/^(what is|whats) (my |the )?(one |single )?(best |smartest |next best |most important |#?1 )(next )?(move|thing|step|action|thing to do|thing i (can|should) do)( to do)?( right now| now| today| next| tonight)?$/.test(t) || /^(my |the )?((next )?best( next)?|next|smartest) move( now| today)?$/.test(t) || /^(whats|what is) (my |the )?(next (move|step|action)|one thing( to do)?)( right now| now| today)?$/.test(t) || /^what (should|do|can) i do (next|now|right now|first|with my time|this (morning|afternoon|evening))( and why)?$/.test(t) || /^(give me|tell me) (one thing|the one thing|my next move|the next move|my best next move)( to do)?( now| right now| next| today)?$/.test(t) || /^(im bored|i have (some )?(free time|time|an hour)|whats next( for me)?)$/.test(t)) return 'next';
  if (/^(any|what|whats|what are|which|show me|list|tell me)? ?(my |the |are my )?(upcoming |coming |next )?deadlines?( coming( up)?| do i have| this week| next week| are coming( up)?| soon)?$/.test(t) || /^(what )?(am|did) i (forgetting|missing|forget) ?(anything|something)?( important)?( today| this week)?$/.test(t) || /^(is )?(there )?(anything|something) (i am|im|i) (forgetting|missing|should not forget|shouldnt forget)$/.test(t) || /^(whats|what is) coming up$/.test(t)) return 'due';
  if (/\b(brief|briefing|rundown|run down|sitrep|recap|wrap ?up|update|check ?in|report|debrief)\b/.test(t) && t.split(' ').length <= 8) {
    if (/\b(morning|start of day)\b/.test(t)) return 'morning'; if (/\b(midday|noon|lunch|lunchtime|afternoon)\b/.test(t)) return 'midday'; if (/\b(evening|tonight|end of (the )?day|night|nightly)\b/.test(t)) return 'evening';
    if (/^(wrap ?up|recap)( my| the)? (day|today)$/.test(t)) return 'evening';
    if (/^(brief me|give me (a|the|my) (brief|briefing|rundown|recap|update)|briefing|update me|recap|daily (brief|briefing|report|recap)|my (daily )?(brief|briefing)|quick (brief|update|recap)|run ?down)( on)?( my| the)?( today| day| now| for today| right now)?$/.test(t)) return 'day';
  }
  if (/^(brief me|briefing|give me (a|the) (brief|briefing|rundown)|rundown|whats the plan|what is the plan|plan)( on| for)? (tomorrow|(on )?(next )?(mon|tues|wednes|thurs|fri|satur|sun)day)$/.test(t) || /^(what does|how does) (my )?(tomorrow|(mon|tues|wednes|thurs|fri|satur|sun)day) look( like)?$/.test(t) || /^whats (up |on |happening )?tomorrow$/.test(t)) return 'that';
  return '';
}
const slotOf = (h) => (h >= 5 && h < 12 ? 'morning' : h >= 12 && h < 17 ? 'midday' : h >= 17 && h < 22 ? 'evening' : 'night');
/** "since monday" / "since yesterday" / "this week" -> a day, or '' = since his last visit */
export function sinceDay(text, today) {
  const q = N(text); if (/ (yesterday|last night|overnight) /.test(q)) return addDays(today, -1); if (/ today /.test(q)) return today; if (/ (this|last|past) week /.test(q)) return addDays(today, -7);
  const i = WD.findIndex((d) => q.includes(` ${d} `)); if (i >= 0) return addDays(today, -((new Date(today + 'T12:00:00Z').getUTCDay() - i + 7) % 7 || 7));
  return '';
}
/** a note for him, not for a programmer: one whole sentence, no file, no code word, no version */
export const plainNote = (t) => { const s = str(sentences(String(t || '').replace(/^[\d-]+ ~?[\d:]+ ET: /, ''))[0], 400); return s.length >= 20 && s.length <= 170 && /[.!?]$/.test(s) && !HIDDEN.test(s) && safe(s) === s && !/\.(py|js|json|bat|md|csv)\b|\bv\d+\b|_|\b(PF|SHA|repo|branch|commit|deploy|cache|webhook|ntfy|self.heal|PC posts?|finder loop|entries)\b|https?:|localhost|\/[a-z]+\//i.test(s) ? s : ''; };

export function createWatchPack(opts) {
  const o = obj(opts), nowMs = () => { const n = typeof o.now === 'function' ? o.now() : Date.now(); return n instanceof Date ? n.getTime() : Number(n) || Date.now(); };
  const store = () => { if (o.storage) return o.storage; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (_) { return null; } };
  const rd = (k) => { try { const s = store(), v = s ? s.getItem(k) : null; return v ? JSON.parse(v) : null; } catch (_) { return null; } };
  const has = (k) => { try { const s = store(); return !!(s && s.getItem(k)); } catch (_) { return true; } };
  const cache = {}, net = (path, how) => { const k = how + path, c = cache[k]; if (c && Date.now() - c.at < 60e3) return c.p;
    const p = (async () => { try { const a = new AbortController(), tm = setTimeout(() => a.abort(), 6000), r = await fetch(SITE + path + '?t=' + Math.floor(Date.now() / 60e3), { cache: 'no-store', signal: a.signal }); clearTimeout(tm); return r.ok ? await r[how]() : null; } catch (_) { return null; } })();
    cache[k] = { at: Date.now(), p }; p.then((v) => { if (v == null) delete cache[k]; }); return p; };
  const g0 = typeof o.get === 'function' ? o.get : typeof o.getJSON === 'function' ? o.getJSON : (p) => net(p, 'json');
  const get = async (p) => { try { return await g0(p); } catch (_) { return null; } };
  const getText = async (p) => { try { return typeof o.getText === 'function' ? await o.getText(p) : typeof o.get === 'function' || typeof o.getJSON === 'function' ? null : await net(p, 'text'); } catch (_) { return null; } };
  const Now = isObj(o.where) && typeof o.where.world === 'function' ? o.where : createNow({ get, now: nowMs, storage: o.storage, ...(typeof o.live === 'function' ? { live: o.live } : {}) });
  let PM = o.planner || null; const planner = async () => { try { return PM || (PM = await import('../renaissance/plancore.js?v=7')); } catch (_) { return null; } };

  /* ---------------------------------------------------------------------------------------------- everything he could need to hear, read once */
  async function load() {
    const [W, P, dec, acc, wr] = await Promise.all([Now.world().catch(() => null), planner(), get('business/decisions.json'), get('business/accounts.json'), get('nq/week_review.json')]);
    const t = nowMs(), today = etDay(t), hm = etHm(t), S = { W: W || { rows: [], week: [], clock: [], events: [], goals: {}, news: null }, P, t, today, hm, h: +hm.slice(0, 2), acc: obj(acc), dec: obj(dec), weeks: arr(obj(wr).weeks).filter(isObj), files: !!(W && (arr(W.rows).length || arr(W.week).length)) };
    phoneOf(S);
    const d0 = S.W.week.find((w) => !w.auto && w.date >= today && /7 days|keep-alive/i.test(`${w.what} ${w.why}`)), cut = d0 ? (/\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(String(d0.what)) || [])[1] || '' : '';
    /* the 7-day clocks: soonest first, today's is gone once its hour has passed */
    S.clocks = arr(S.W.clock).map((c) => { if (c.date) return c; for (let i = 0; i < 14; i++) if (dayName(addDays(today, i)) === c.day) return { ...c, date: addDays(today, i) }; return c; }).filter((c) => isDay(c.date) && c.date >= today && !c.names.some((n) => HIDDEN.test(n))).map((c) => ({ ...c, cut: d0 && d0.date === c.date ? cut : '' })).filter((c) => !(c.date === today && hm >= (c.cut ? hm24(c.cut) : '16:00')));
    /* did it happen? a clock whose last day has passed with no newer trade in the file, and the trades that did arrive */
    const wk = S.weeks.find((x) => arr(x.clock).length), raw = wk ? wk.clock.filter((c) => isObj(c) && isDay(c.hard) && !HIDDEN.test(c.name)) : [], nm = (c) => (/^rapid2$/i.test(c.name) ? 'Rapid EOD 25K #2' : str(c.name, 40));
    /* an account whose newer last day stands in the plan (his word, or a later report) has traded: nothing to ask about */
    const who = (n) => String(n).toLowerCase().replace(/^zlarior 50k$/, 'zlarior').replace(/^atlas\b.*$/, 'atlas').replace(/^rapid2$/, 'rapid eod 25k #2'), told = new Set(S.clocks.flatMap((c) => c.names.map(who)));
    S.silent = raw.filter((c) => !told.has(who(c.name)) && c.hard >= addDays(today, -4) && (c.hard < today || (c.hard === today && hm >= (d0 && d0.date === today && cut ? hm24(cut) : '16:00')))).map(nm); S.silentDays = [...new Set(raw.filter((c) => S.silent.includes(nm(c))).map((c) => c.hard))].sort(); S.silentDay = S.silent.length ? raw.filter((c) => S.silent.includes(nm(c))).map((c) => c.hard).sort()[0] : '';
    S.fed = raw.filter((c) => isDay(c.last_fill) && c.last_fill <= today && c.hard > today).map((c) => ({ n: nm(c), d: c.last_fill, until: c.hard }));
    S.asks = askTodos(S.dec, today).concat(arr(S.dec.items).filter((x) => isObj(x) && x.status === 'open' && x.question)).map((x) => ({ q: str(x.question, 240), short: clip(str(x.question, 240).replace(/\s*\([^)]*\)/g, ''), 90), by: str(x.by, 60), why: str(safe(x.why), 220), added: str(x.added, 10), id: str(x.id || x.question, 60) })).filter((x) => x.q && safe(x.q) === x.q && !HIDDEN.test(x.q));
    S.news = arr(S.W.news).filter((e) => isObj(e) && isDay(e.date)).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time));
    return S;
  }
  /** this phone: the Planner's tasks and events, reminders, bills (Personal only while it has no passcode). Read only */
  function phoneOf(S) {
    const P = S.P, x = { tasks: [], ev: () => [], rem: [], bills: [], on: false, today: S.today }; S.ph = x; if (!P) return;
    const T = rd(P.TASKS_KEY), R = rd(P.KEY); x.today = P.dayOf(new Date(S.t)); x.min = P.nowOf(new Date(S.t)).min; x.on = Array.isArray(T) || isObj(R);
    try { x.tasks = P.normTasks(arr(T)); } catch (_) { x.tasks = []; }
    let st = null; try { st = P.normState(isObj(R) ? R : null); } catch (_) { st = null; }
    const locked = has('ren.personal.lock'), per = locked ? null : rd('ren.personal.v1'), G = locked ? null : rd('ren.personal.google.events');
    x.ev = (day) => { let l = []; try { l = st ? P.expand(st.events, day, day).filter((e) => !(per && String(e.id || '').startsWith('pws'))).map((e) => ({ t: str(e.title, 80), s: e.start || '', e: e.end || '' })) : []; } catch (_) { l = []; }
      for (const s of arr(obj(per).shifts)) if (isObj(s) && P.hmOk(s.start) && (s.kind === 'once' ? s.date === day : arr(s.days).includes(P.dow(day)))) l.push({ t: `Work${s.place ? ` at ${str(s.place, 40)}` : ''}`, s: s.start, e: s.end || '' });
      if (isObj(G) && S.t - (num(G.at) || 0) < 36 * 36e5) for (const e of arr(G.events)) { if (!isObj(e) || !e.t || !e.s) continue; const d = e.ad ? String(e.s).slice(0, 10) : P.dayOf(new Date(e.s)); if (d === day && !l.some((y) => y.t.toLowerCase() === String(e.t).toLowerCase())) l.push({ t: str(e.t, 80), s: e.ad ? '' : P.toHm(P.nowOf(new Date(e.s)).min), e: '' }); }
      return l.filter((e) => e.t).sort((a, b) => (a.s || '99').localeCompare(b.s || '99')); };
    x.rem = arr(obj(rd('jarvis.assistant.v1')).reminders).filter((r) => isObj(r) && r.text && !r.fired && num(r.at) != null).map((r) => ({ t: str(r.text, 80), at: r.at, day: P.dayOf(new Date(r.at)), s: P.toHm(P.nowOf(new Date(r.at)).min) })).sort((a, b) => a.at - b.at);
    x.bills = arr(obj(per).bills).filter((b) => isObj(b) && b.name && P.validDay(b.due) && !b.autopay).map((b) => { let d = b.due, n = 0; if (b.every !== 'once') while (d < x.today && n++ < 600) d = b.every === 'week' ? P.addDays(d, 7) : P.addMonths(b.due, n * (b.every === 'year' ? 12 : 1), b.dom || +b.due.slice(8)); return { t: str(b.name, 60), usd: num(+b.amount) || 0, day: d }; }).filter((b) => b.day >= x.today).sort((a, b) => a.day.localeCompare(b.day));
    x.late = x.tasks.filter((t) => P.isOverdue(t, x.today)).sort(P.sortTasks); x.due = x.tasks.filter((t) => P.isToday(t, x.today)).sort(P.sortTasks);
    x.done = x.tasks.filter((t) => t.done && t.doneAt && P.dayOf(new Date(t.doneAt)) === x.today);
    x.on2 = (day) => x.tasks.filter((t) => !t.done && t.due === day && t.status !== 'someday').sort(P.sortTasks);
  }
  const word = (S, d) => { const n = gap(S.today, d); return n === 0 ? 'today' : n === 1 ? 'tomorrow' : dayName(d); };
  const list = (l, n) => { const a = l.slice(0, n).map((t) => clip(t, 60)); return a.join('; ') + (l.length > n ? `; and ${l.length - n} more` : ''); };
  const LINK = { planner: ['renaissance/planner.html', 'Planner'], decide: ['business/plan.html#decide', 'Decisions'], mffu: ['renaissance/mffu.html', 'MFFU center'], goals: ['business/goals.html', 'Goals'], week: ['nq/week.html', 'Week in review'], personal: ['renaissance/personal.html', 'Personal'], agency: ['agency/', 'Agency'] };
  const FOLLOW = { next: 'What should I do next?', due: 'Any deadlines?', changed: 'What changed since yesterday?', week: 'How was my week?', acc: 'How are my accounts?' };
  function reply(S, id, lines, x) {
    const e = obj(x), text = safe(lines.filter(Boolean).join('\n')).trim(); if (!text) return null;
    const own = !!S.used, src = [e.src || (S.W.goals && S.W.goals.updated ? `Goals page, ${dayName(String(S.W.goals.updated).slice(0, 10))}` : ''), S.acctUsed && S.W.t0 ? (S.W.acct ? 'the PC, live' : `the PC's last report, ${dayName(etDay(S.W.t0 * 1000))}`) : '', own ? 'your Planner and Personal, on this phone' : ''].filter(Boolean);
    return { text, say: safe(e.say || text.replace(/\n+/g, ' ')).replace(/;/g, ','), intent: 'w_' + id, from: cap(src.join(' · ')), links: arr(e.links).map((k) => LINK[k]).filter(Boolean).map((l) => ({ href: SITE + l[0], label: l[1] })), follow: arr(e.follow).map((k) => FOLLOW[k]).filter(Boolean).slice(0, 3), ...(e.visual ? { visual: e.visual } : {}), ...(own ? { private: true } : {}) };
  }
  const mine = (S, v) => { if (v) S.used = true; return v; };

  /* ---------------------------------------------------------------------------------------------- the sentences */
  const who = (c) => needs(c).replace(/ by .*$/, ''), by = (S, d) => (gap(S.today, d) <= 1 ? word(S, d) : 'by ' + word(S, d));
  const clockLine = (S, c) => { const d = gap(S.today, c.date); const all = c.names.length > 2 && c.names.length === arr(obj(S.W).rows).length; return `${all ? `All ${who(c)} ${by(S, c.date)}` : `${who(c)} ${by(S, c.date)}: ${and(c.names)}`}. ${botStart(c.cut, c.date, S.t).line}${d === 0 ? ` ${CLICK}` : ''}`; };
  /** what losing those accounts costs, from his own files: the profit on the funded one, the price of a new eval */
  function stake(S, names, short) {
    const note = str(S.acc.note, 900), price = (n) => { const p = /ATLAS|25K #2/.test(n) && !/Rapid/.test(n) ? 'Builder 25K' : /Rapid/.test(n) ? 'Rapid EOD 25K' : /50K/.test(n) ? 'Builder 50K' : '', m = p && new RegExp(p + ' \\$([\\d.]+\\d)').exec(note); return m ? +m[1] : null; };
    const at = arr(S.W.rows).find((r) => r.funded), has0 = at && names.some((n) => /atlas/i.test(n)), rest = names.filter((n) => !/atlas/i.test(n)), sum = rest.reduce((s, n) => (s == null || price(n) == null ? null : s + price(n)), 0), out = [];
    if (has0 && at.bal > 0) { S.acctUsed = true; out.push(`ATLAS's ${usd(at.bal, true)} would be lost`); } if (rest.length && sum) out.push(`${rest.length === 1 ? 'a new ' + (/Rapid/.test(rest[0]) ? 'Rapid' : 'eval') : one(rest.length, 'new eval')} cost${rest.length === 1 ? 's' : ''} ${cents(sum)}`);
    if (short && out.length) return `At stake: ${and(out.map((t) => t.replace(' would be lost', '').replace(/ costs? (\$[\d.]+)$/, ' at $1')))}.`;
    return out.length ? `MFFU can close an account after 7 days without a trade: ${and(out)}.` : 'MFFU can close an account after 7 days without a trade.';
  }
  function tightest(S) { const r = arr(S.W.rows).filter((x) => x.room != null && x.max).sort((a, b) => a.room / a.max - b.room / b.max)[0]; return r || null; }
  function moneyLine(S) {
    const a = arr(S.W.rows).find((r) => r.funded), t = tightest(S); if (!a && !t) return ''; S.acctUsed = true;
    return [a && a.go != null ? (a.go > 0 ? `${a.name.replace(/ funded$/, '')} is ${usd(a.go)} from its first payout.` : `${a.name.replace(/ funded$/, '')} can ask for its first payout now.`) : '', t ? `Tightest: ${t.name}, ${usd(t.room)} of ${usd(t.max)} room.` : ''].filter(Boolean).join(' ');
  }
  const silentWho = (S) => (S.silent.length > 3 ? `${S.silent.length} accounts` : and(S.silent));
  const silentLine = (S) => `I have no report of a trade for ${silentWho(S)}.`, silentWhy = (S) => `${S.silentDays.length > 1 ? `Their last days were ${and(S.silentDays.map((d) => (d === S.today ? 'today' : dayName(d))))}` : `${S.silentDay === S.today ? 'Today was' : dayName(S.silentDay) + ' was'} the last day`}.${S.W.t0 ? ` The PC last reported ${dayName(etDay((S.W.heard || S.W.t0) * 1000))}${S.W.heard && etDay(S.W.heard * 1000) !== etDay(S.W.t0 * 1000) ? `, its last account numbers are from ${dayName(etDay(S.W.t0 * 1000))}` : ''}.` : ''} It may be done and not reported yet.`;
  const fedLine = (S, l) => { const until = l.map((x) => x.until).sort()[0]; return `${l.length > 3 ? `${l.length === arr(S.W.rows).length ? 'All ' : ''}${l.length} accounts` : and(l.map((x) => x.n))} got ${l.length === 1 ? 'its' : 'their'} trade${l.every((x) => x.d === l[0].d) ? ` ${word(S, l[0].d) === 'today' ? 'today' : 'on ' + dayName(l[0].d)}` : ''}: safe until ${dayName(until)}.`; };
  const pauseLine = (S) => (S.W.paused ? `Trading is paused until ${S.W.pause.label}${S.W.isOff ? '; the PC and bots are off by your choice' : ''}.` : S.W.isOff ? 'The PC and bots are off today, by your choice.' : '');
  function newsLine(S, days) { const e = S.news.find((x) => x.date > S.today || (x.date === S.today && x.time > S.hm)); return e && gap(S.today, e.date) <= days ? `Big news: ${news(e.title)}, ${word(S, e.date)}, ${hm12(e.time)} ET.` : ''; }
  /** the dated steps of his plan that are his and are not a click of Claude's; a clock day is said by the clock itself */
  const planned = (S, to) => arr(S.W.week).filter((w) => !w.auto && w.date >= S.today && w.date <= to && !S.clocks.some((c) => c.date === w.date) && !S.asks.some((a) => /atlas/i.test(a.q) && /atlas/i.test(w.what))).map((w) => ({ d: w.date, t: str(w.what, 140).replace(/[.]$/, '') })).filter((w) => w.t && safe(w.t) === w.t && !/\.bat\b|phrase|double-click/i.test(w.t));
  /** the first thing of a day that is his: an event with a time, a reminder, the first task, then the plan */
  function firstOf(S, day, from, etD) {
    const x = S.ph, m = from || '', ev = x.ev(day).filter((e) => e.s && e.s >= m), rm = x.rem.filter((r) => r.day === day && r.s >= m), L = ev.map((e) => ({ s: e.s, t: e.t, own: true })).concat(rm.map((r) => ({ s: r.s, t: r.t, own: true }))).sort((a, b) => a.s.localeCompare(b.s));
    const tk = x.on2 ? x.on2(day) : [];
    if (L[0]) return { t: `${L[0].t}, ${hm12(L[0].s)}`, own: true, timed: true, s: L[0].s, also: L.slice(1).map((e) => e.t).concat(tk.map((t) => t.text)) };
    if (tk[0]) return { t: tk[0].text + (tk[0].time ? ` at ${hm12(tk[0].time)}` : ''), own: true, also: tk.slice(1).map((t) => t.text) };
    const c = S.clocks.find((y) => y.date === (etD || day)); if (c) return { t: `the bot on${c.cut ? ` ${botStart(c.cut, c.date, S.t).by}` : ''} (${one(c.names.length, 'account')} need a trade)`.replace('1 account need', '1 account needs'), clock: c };
    const w = planned(S, etD || day).find((y) => y.d === (etD || day)); return w ? { t: w.t } : null;
  }

  /* ---------------------------------------------------------------------------------------------- the one best next move */
  function moves(S) {
    const L = [], add = (w, x) => { const d = safe(x.do), y = safe(x.why); if (d === str(x.do, 400) || !d.includes(CLICK)) L.push({ w, ...x, do: d, why: y }); }, x = S.ph, wk = new Date(S.today + 'T12:00:00Z').getUTCDay();
    for (const c of S.clocks) { const d = gap(S.today, c.date); if (d === 0) add(100, { id: 'clock', do: `Have the PC and bot on${c.cut ? ` ${botStart(c.cut, c.date, S.t).by}` : ' today'}: it is the last day for ${and(c.names)}`, why: `${stake(S, c.names)} ${CLICK}`, link: 'mffu' }); }
    if (S.silent.length) add(99, { id: 'silent', do: `Check that ${silentWho(S)} got ${S.silent.length > 3 ? 'their' : 'a'} trade${S.silent.length > 3 ? 's' : ''}`, why: `${silentWhy(S)} ${stake(S, S.silent)} ${CLICK}`, link: 'mffu' });
    const a = arr(S.W.rows).find((r) => r.funded); if (a && a.go != null && a.go <= 0) add(98, { id: 'payout', do: 'Ask MFFU for the ATLAS payout', why: `It is at ${usd(a.bal, true)}, past the first payout line. You ask for it yourself on MFFU's site.`, link: 'mffu', acct: true });
    const soon = firstOf(S, x.today, S.P ? S.P.toHm(x.min || 0) : '99'); if (soon && soon.timed && S.P && S.P.toMin(soon.s) - x.min <= 90) add(92, { id: 'event', own: true, do: `Get ready for ${soon.t}`, why: `It starts in ${one(Math.max(1, S.P.toMin(soon.s) - x.min), 'minute')}.`, link: 'planner' });
    const b = x.bills[0]; if (b && gap(x.today, b.day) <= 2) add(90, { id: 'bill', own: true, do: `Pay ${b.t}${b.usd ? `, ${cents(b.usd)}` : ''}`, why: `It is due ${word(S, b.day)}. A late fee is money for nothing.`, link: 'personal' });
    const all = arr(x.late).concat(arr(x.due)), pick = S.P && typeof S.P.top3 === 'function' && all.length ? (() => { try { const r = S.P.top3(x.tasks, x.today)[0], id = r && (r.id || (r.task && r.task.id)); return all.find((t) => t.id === id) || all[0]; } catch (_) { return all[0]; } })() : all[0];
    if (pick) { const late = arr(x.late).includes(pick), money = /\b(quote|proposal|clients?|leads?|website|demo site|shops?)\b/i.test(pick.text); add(late ? 86 : 84, { id: 'task', own: true, do: clip(pick.text, 90), why: `${late ? `It was due ${S.P.dayWordLc(pick.due, x.today)}.` : 'It is due today.'}${/\b(invoice|payment|deposit)\b/i.test(pick.text) ? ' It is money already earned: the sooner it goes out, the sooner it is paid.' : money && S.price ? ` One starter site is ${usd(S.price)} on your price list.` : ''}${all.length > 1 ? ` ${one(all.length - 1, 'other')} after it.` : ' It is the only one left today.'}`, link: 'planner' }); }
    const q = S.asks[0]; if (q) { const od = /atlas/i.test(q.q) && /\b(jan|back)\b/i.test(q.q) ? oddsOf(S.W.goals, 'atlas') : null; add(70, { id: 'decide', do: `Decide: ${dot(q.short)}`.replace(/\?\.$/, '?'), why: `${od ? `If it were on all January, about ${od.good} in 100 to reach the first $250 payout by ${od.by} in a market like 2026, ${od.bad} in 100 in one like 2021-25${od.lostGood != null ? `; the account is lost first in ${od.lostGood} and ${od.lostBad} in 100` : ''} (test runs, not a promise).` : clip(q.why, 200)}${q.by ? ` Tell Claude by ${q.by}.` : ''}`, link: 'decide' }); }
    if (S.price && wk >= 1 && wk <= 5 && S.h >= 10 && S.h < 16) add(75, { id: 'agency', do: 'Call five shops from the agency list', why: `One starter site is ${usd(S.price)} on your price list, and trading pays nothing while it is paused.`, link: 'agency' });
    else if (S.price && S.drafts) add(askNear(S) ? 66 : 72, { id: 'agency', do: `Approve or skip the ${S.drafts} website drafts`, why: `One yes is ${usd(S.price)} on your price list, and nothing goes out until you say yes. Shops are closed now, so desk work first.`, link: 'agency' });      // the same order as think.js: ready money before a decision that is days away
    else if (S.price) add(60, { id: 'agency', do: 'Pick the first five shops to call on the next workday', why: `One starter site is ${usd(S.price)} on your price list.`, link: 'agency' });
    return L.sort((p, n) => n.w - p.w);
  }
  /** is the first decision due today or tomorrow? ("by": "Sun Jan 3, 11 AM ET") */
  const askNear = (S) => { const b = S.asks[0] && S.asks[0].by, d0 = new Date(S.today + 'T12:00:00Z'); return !!b && [0, 1].some((k) => new RegExp(`\\b${new Date(d0.getTime() + k * 864e5).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })}\\b`).test(b)); };
  async function price(S) { const f = obj(await get('agency/offers/offers.json')), p = arr(f.packages).find((x) => isObj(x) && x.id === 'starter'); S.price = p ? num(p.price) : null; S.drafts = num(obj(obj(await get('renaissance/agency_bot.json')).pipeline).waiting) || 0;}
  async function next(S) {
    await price(S); const L = moves(S), m = L[0], c = S.clocks[0]; if (!m) return S.files ? reply(S, 'next', ['Nothing needs you right now.', newsLine(S, 7)], { follow: ['due', 'changed'] }) : null;
    if (m.own) mine(S, 1); const n = L.find((x) => x.id !== m.id); if (n && n.own) mine(S, 1); if (m.acct) S.acctUsed = true;
    return reply(S, 'next', [dot(m.do), `Why: ${m.why}`, n ? `Then: ${dot(n.do)}` : '', c && c.date > S.today ? `Coming: ${clockLine(S, c)}` : ''], { say: `${dot(m.do)} ${m.why}`, links: [m.link, n && n.link].filter((x, i, a) => x && a.indexOf(x) === i), follow: ['due', 'changed'] });
  }

  /* ---------------------------------------------------------------------------------------------- the briefings */
  function dayList(S, day, from) {
    const x = S.ph, ev = x.ev(day).filter((e) => !e.s || e.s >= (from || '')), tk = day === x.today ? arr(x.late).concat(arr(x.due)) : x.on2 ? x.on2(day) : [], rm = x.rem.filter((r) => r.day === day && r.s >= (from || '')), out = ev.map((e) => (e.s ? hm12(e.s) + ' ' : '') + e.t).concat(rm.map((r) => `${hm12(r.s)} ${r.t}`), tk.map((t) => t.text)); mine(S, out.length); return out;
  }
  async function briefDay(S, kind) {
    const x = S.ph, hello = { morning: 'Good morning.', midday: 'Good afternoon.', evening: 'Good evening.' }[slotOf(S.h)] || 'Hello.', now5 = S.P ? S.P.toHm(x.min || 0) : '', c = S.clocks[0], left = dayList(S, x.today, kind === 'morning' ? '' : now5), L = [];
    if (S.silent.length) L.push(`${hello} ${silentLine(S)} ${silentWhy(S)}`, c && c.date === S.today ? clockLine(S, c) : '');
    else if (c && c.date === S.today) L.push(`${hello} One thing matters today: ${uncap(clockLine(S, c))}`);
    else { const f = left[0]; L.push(f ? `${hello} ${left.length === 1 ? 'One thing' : left.length + ' things'} ${kind === 'midday' ? 'left ' : ''}today: ${dot(list(left, 3))}` : `${hello} ${x.on ? 'Nothing is on your list today' : 'Nothing is due today'}.`); }
    if (left.length && (S.silent.length || (c && c.date === S.today))) L.push(`Your list: ${dot(list(left, 3))}`);
    if (kind === 'midday' && arr(x.done).length) { mine(S, 1); L.push(`Done so far: ${dot(list(x.done.map((t) => t.text), 3))}`); }
    L.push(pauseLine(S), moneyLine(S));
    if (c && c.date > S.today) L.push(`Next deadline: ${clockLine(S, c)}`);
    L.push(newsLine(S, 7)); await price(S); const m = moves(S)[0], dc = S.asks[0];
    if (m && !/^(clock|task|event)$/.test(m.id)) { if (m.own) mine(S, 1); L.push(`Best next move: ${dot(m.do).replace(/\?\.$/, '?')}`); } else if (dc) L.push(`Waiting on your yes or no: ${dc.short}`);
    return reply(S, kind, L, { say: L.slice(0, 1).concat(L.slice(1).filter(Boolean).slice(0, 3)).join(' '), links: ['planner', S.asks.length ? 'decide' : 'mffu'], follow: ['next', 'changed', 'acc'] });
  }
  /** a named day, short: its last days, his list, the news, the plan's own step */
  function that(S, text) {
    const q = N(text), i = WD.findIndex((d) => q.includes(` ${d} `)), n = / tomorrow /.test(q) ? 1 : i < 0 ? 1 : (i - new Date(S.today + 'T12:00:00Z').getUTCDay() + 7) % 7 || 7, d = addDays(S.today, n), pd = S.P ? S.P.addDays(S.ph.today, n) : d, L = [], c = S.clocks.find((x) => x.date === d), l = dayList(S, pd, ''), e = S.news.filter((x) => x.date === d), w = planned(S, d).filter((x) => x.d === d);
    if (c) L.push(`${dayName(d)}: ${who(c)}, and it is the last day: ${and(c.names)}. ${botStart(c.cut, c.date, S.t).line}`); if (l.length) L.push(`${L.length ? 'Your list' : dayName(d)}: ${dot(list(l, 5))}`); w.forEach((x) => L.push(`${L.length ? 'The plan' : dayName(d)}: ${dot(x.t)}`)); e.forEach((x) => L.push(`${L.length ? 'Big news' : dayName(d) + ', big news'}: ${news(x.title)}, ${hm12(x.time)} ET.`));
    if (!L.length) L.push(`Nothing is planned for ${n === 1 ? 'tomorrow' : dayName(d)}.`); if (S.W.paused && !(S.W.pause.until && d >= S.W.pause.until)) L.push(`Trading is still paused that day (until ${S.W.pause.label}).`);
    return reply(S, 'that', L, { links: ['planner', 'goals'], follow: ['due', 'next'] });
  }
  /** evening and good night: what got done, what did not, the first thing of the next day, the next deadline */
  function close(S, night) {
    const x = S.ph, wee = S.h < 5, nx = wee ? x.today : S.P ? S.P.addDays(x.today, 1) : addDays(S.today, 1), Snx = wee ? S.today : addDays(S.today, 1), open = wee ? arr(x.late) : arr(x.late).concat(arr(x.due)), f = firstOf(S, nx, wee && S.P ? S.P.toHm(x.min || 0) : '', Snx), L = [], c = S.clocks[0], when = wee ? 'Today' : 'Tomorrow';
    if (f && f.own) mine(S, 1); const ck = f && f.clock ? f.clock : null, e = S.news.find((y) => y.date === Snx);
    const first = ck ? `${when}'s first thing: ${who(ck)}, and it is the last day: ${and(ck.names)}. ${botStart(ck.cut, ck.date, S.t).line}` : f ? `${when}'s first thing: ${dot(clip(f.t, 90))}${arr(f.also).length ? ` Then ${dot(list(f.also, 2))}` : ''}` : e ? `Nothing on your list for ${when.toLowerCase()}. Big news: ${news(e.title)}, ${hm12(e.time)} ET.` : `Nothing is planned for ${when.toLowerCase()}.`;
    L.push(night ? `Good night. ${first}` : arr(x.done).length ? `Done today: ${dot(list(x.done.map((t) => t.text), 3))}` : x.on ? 'Nothing was checked off today.' : '');
    if (arr(x.done).length) mine(S, 1);
    if (open.length) { mine(S, 1); L.push(`Not done: ${dot(list(open.map((t) => t.text), 3))} Say "${open.length === 1 ? `move ${clip(open[0].text, 60).toLowerCase()} to tomorrow` : 'move everything to tomorrow'}" and I will.`); } else if (night && arr(x.done).length) L.push(`Everything on today's list is done (${x.done.length}).`);
    if (S.silent.length) L[night ? 'push' : 'unshift'](`${silentLine(S)} ${silentWhy(S)} ${CLICK}`);
    if (!night) L.push(first);
    if (c && c !== ck) L.push(`${night ? 'Next deadline' : 'Coming'}: ${clockLine(S, c)}`);
    if (e && f) L.push(`Big news ${when.toLowerCase()}: ${news(e.title)}, ${hm12(e.time)} ET.`);
    if (!night) L.push(pauseLine(S), S.asks[0] ? `Waiting on your yes or no: ${S.asks[0].short}${S.asks[0].by ? ` By ${S.asks[0].by}.` : ''}` : '');
    if (night && !c && !e && !open.length) L.push(pauseLine(S));
    return reply(S, night ? 'night' : 'evening', L, { links: ['planner'], follow: night ? [] : ['next', 'week'], say: L.filter(Boolean).slice(0, 3).join(' ').replace(/ Say "move [^"]+" and I will\./, '') });
  }
  function week(S) {
    const w = S.weeks.find((x) => isObj(x.totals) && num(x.totals.usd) != null && x.totals.n != null), x = S.ph, L = [], pv = w ? S.weeks[S.weeks.indexOf(w) + 1] : null, end = w && isDay(w.key) ? addDays(w.key, 4) : '';
    if (w) { const T = w.totals; L.push(T.n ? `${w.label}: ${usd(T.usd, true)} over ${one(T.n, 'trade')}, ${T.wins || 0} won.${pv && isObj(pv.totals) && num(pv.totals.usd) != null ? ` The week before: ${usd(pv.totals.usd, true)}.` : ''}` : `${w.label}: no trades.`);
      const by = arr(w.accounts).filter((a) => isObj(a) && num(a.usd) != null && a.n && !HIDDEN.test(a.name)).sort((a, b) => a.usd - b.usd); if (by.length > 1) { const lo = by[0], hi = by[by.length - 1]; L.push(lo.usd < 0 && hi.usd <= 0 ? `Biggest loss: ${lo.name}, ${usd(lo.usd)}.` : `Best: ${hi.name}, ${usd(hi.usd, true)}. Worst: ${lo.name}, ${usd(lo.usd, true)}.`); } }
    if (S.P) { const ws = S.P.addDays(x.today, -6), d = x.tasks.filter((t) => t.done && t.doneAt && S.P.dayOf(new Date(t.doneAt)) >= ws); if (d.length) { mine(S, 1); L.push(`You finished ${one(d.length, 'task')} in the last 7 days.`); } }
    L.push(pauseLine(S));
    const to = addDays(S.today, 9), up = S.clocks.filter((c) => c.date <= to).map((c) => ({ d: c.date, t: `${who(c)}${c.cut ? `, bot on ${botStart(c.cut, c.date, S.t).by}` : ''}` })).concat(planned(S, to), S.news.filter((e) => e.date > S.today && e.date <= to).map((e) => ({ d: e.date, t: `${news(e.title)}, ${hm12(e.time)} ET` }))).sort((a, b) => a.d.localeCompare(b.d));
    if (up.length) L.push(`Coming: ${up.slice(0, 4).map((u) => `${dayName(u.d)}, ${u.t}`).join('; ')}.`);
    if (S.asks[0]) L.push(`Waiting on your yes or no: ${S.asks[0].short}`); if (!L.filter(Boolean).length) return null;
    const v = w ? arr(w.days).filter((d) => isObj(d) && num(d.usd) != null && d.dow).map((d) => ({ d: d.dow, v: d.usd, label: usd(d.usd, true) })) : [];
    return reply(S, 'week', L, { src: w ? `Week in review, ${w.label}` : '', links: ['week', 'goals'], follow: ['next', 'due'], say: L.filter(Boolean).slice(0, 3).join(' '), ...(v.length && w.totals.n ? { visual: { kind: 'week', title: w.label, unit: '$', data: { days: v }, from: 'Week in review' } } : {}), end });
  }
  function due(S) {
    const x = S.ph, L = [], to = addDays(S.today, 10), add = (d, t, own, s) => L.push({ d, t, own, s: s || '99' });
    S.clocks.filter((c) => c.date <= to).forEach((c) => add(c.date, `${who(c)}: ${and(c.names)}${c.cut ? `. Bot on ${botStart(c.cut, c.date, S.t).by}` : ''}`, false, '00'));
    planned(S, to).forEach((w) => add(w.d, w.t, false, '01'));
    if (S.silent.length) L.push({ d: '', t: `${silentLine(S).replace(/\.$/, '')}. It may be done and not reported yet`, own: false, s: '00', h: 'Check' });
    x.bills.filter((b) => b.day <= to).slice(0, 3).forEach((b) => add(b.day, `${b.t}${b.usd ? `, ${cents(b.usd)}` : ''}`, true)); arr(x.late).slice(0, 3).forEach((t) => add(t.due, `${clip(t.text, 70)} (overdue)`, true));
    x.tasks.filter((t) => !t.done && t.due && t.due >= x.today && t.due <= to && t.status !== 'someday').sort((a, b) => a.due.localeCompare(b.due)).slice(0, 4).forEach((t) => add(t.due, clip(t.text, 70), true, t.time));
    for (const a of S.asks.filter((y) => y.by).slice(0, 2)) { const m = /\b([A-Z][a-z]{2}) (\d{1,2})\b(?!:)/.exec(a.by.replace(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) /, '')); let d = ''; if (m) for (let i = 0; i < 40 && !d; i++) if (dayName(addDays(S.today, i)).endsWith(` ${m[1]} ${m[2]}`)) d = addDays(S.today, i); if (d) add(d, `Your answer: ${a.short}`, false, hm24(a.by)); }
    L.sort((a, b) => a.d.localeCompare(b.d) || a.s.localeCompare(b.s)); const top = L.slice(0, 7); if (top.some((y) => y.own)) mine(S, 1);
    if (!top.length) return S.files ? reply(S, 'due', ['Nothing is due in the next 10 days.', newsLine(S, 10)], { follow: ['next'] }) : null;
    const seen = {}, rows = top.map((y) => { const d = y.h || (y.d < S.today ? 'Overdue' : cap(word(S, y.d))), h = seen[d] ? '' : d; seen[d] = 1; return { h: d, t: y.t, h1: h }; });
    return reply(S, 'due', rows.map((r) => `${r.h}: ${dot(r.t).replace(/\?\.$/, '?').replace(/ \(overdue\)\.$/, '.')}`).concat(L.length > 7 ? [`And ${L.length - 7} more on your list.`] : []), { say: `${one(top.length, 'thing')} coming. First, ${uncap(rows[0].h)}: ${dot(rows[0].t)}`, links: ['mffu', 'planner'], follow: ['next'] });
  }

  /* ---------------------------------------------------------------------------------------------- his last visit, and what is different */
  const mem = () => { const m = obj(rd(KEY)); return { v: 1, days: obj(m.days), last: isObj(m.last) ? m.last : null, prev: isObj(m.prev) ? m.prev : null, said: obj(m.said), hush: obj(m.hush), n: isObj(m.n) ? m.n : { d: '', k: 0 } }; };
  const put = (m) => { try { const s = store(); if (s) s.setItem(KEY, JSON.stringify(m)); } catch (_) { /* full: he just hears it again */ } };
  const picture = (S) => ({ at: S.t, a: arr(S.W.rows).map((r) => [r.key, r.name, Math.round(r.bal * 100) / 100, r.room, r.t]), p: S.W.paused ? S.W.pause.label : '', q: S.asks.map((x) => x.id), c: S.clocks.map((c) => c.date) });
  async function visit(S0) {
    const S = S0 || (await load()); if (!S.files) return null; const m = mem(), pic = picture(S), d = S.today;
    if (m.last && S.t - m.last.at > 45 * 60e3) m.prev = m.last; m.last = m.last && S.t - m.last.at <= 45 * 60e3 ? { ...pic, at0: m.last.at0 || m.last.at } : pic; if (!m.days[d]) m.days[d] = pic;
    for (const k of Object.keys(m.days).sort().slice(0, -8)) delete m.days[k]; for (const box of ['said', 'hush']) for (const k of Object.keys(m[box])) if (S.t - m[box][k] > 12 * 864e5) delete m[box][k];
    put(m); return pic;
  }
  /** the picture he last saw before that day ended: the oldest one kept from that day on, else his last visit */
  function before(S, since) { const m = mem(); if (!since) return m.prev || (m.last && S.t - m.last.at > 45 * 60e3 ? m.last : null); const k = Object.keys(m.days).sort().filter((d) => d <= since).pop(); return k ? m.days[k] : null; }
  async function changed(S, text) {
    const want = sinceDay(text, S.today), old = before(S, want), since = want || (old ? etDay(old.at) : addDays(S.today, -1)), t0 = old && !want ? old.at / 1000 : Date.parse(since + 'T05:00:00Z') / 1000, L = [], add = (w, t) => { const y = safe(t); if (y && !HIDDEN.test(y)) L.push({ w, t: y }); };
    const [rs, rooms] = await Promise.all([get('nq/hubs/research.json'), getText('renaissance/rooms.js')]);
    /* 1. his accounts, dollar for dollar */
    let same = 0; const base = {}; if (old) arr(old.a).forEach((x) => { base[x[0]] = x; });
    for (const r of arr(S.W.rows)) { const b = base[r.key]; if (!b) continue; const d = r.bal - b[2], rm = r.room != null && b[3] != null ? r.room - b[3] : 0; if (Math.abs(d) < 1 && Math.abs(rm) < 1) { same++; continue; } S.acctUsed = true; add(100, `${r.name}: ${usd(b[2])} to ${usd(r.bal)} (${usd(d, true)})${r.room != null ? `, ${usd(r.room)} room` : ''}.`); }
    const rep = S.W.t0 && S.W.t0 >= t0;
    /* 2. trading on or off */
    if (old && (old.p || '') !== (S.W.paused ? S.W.pause.label : '')) add(95, S.W.paused ? `Trading is now paused until ${S.W.pause.label}.` : 'The trading pause has ended on the plan.');
    /* 3. deadlines that came closer */
    const c = S.clocks[0]; if (c) { const d = gap(S.today, c.date), was = gap(since, c.date); if (d <= 3 && was > d) add(90, `${and(c.names)}: ${d === 0 ? 'today is the last day' : d === 1 ? 'one day left' : `${d} days left`} to get a trade (${dayName(c.date)}).${c.cut ? ` ${botStart(c.cut, c.date, S.t).line}` : ''}`); }
    if (S.silent.length) add(97, `${silentLine(S)} ${silentWhy(S)}`); const fed = S.fed.filter((x) => x.d >= since && (old ? x.d > etDay(old.at) || x.d === S.today : true)); if (fed.length) add(88, fedLine(S, fed));
    /* 4. yes / no questions: new, and answered */
    const nq = S.asks.filter((q) => (old ? !arr(old.q).includes(q.id) : q.added && q.added >= since)); if (nq.length) add(80, `New question for you: ${nq[0].short}${nq.length > 1 ? ` (and ${nq.length - 1} more)` : ''}`);
    const ans = arr(S.dec.items).filter((x) => isObj(x) && x.answered && x.status !== 'open' && (/(\d{4}-\d\d-\d\d)/.exec(String(x.answered)) || [])[1] >= since); if (ans.length) add(60, `Decided: ${clip(String(ans[0].question).replace(/\s*\([^)]*\)/g, '').replace(/\?.*$/, ''), 90)}: ${/^(yes|live|done)$/.test(ans[0].status) ? 'yes' : ans[0].status}.`);
    /* 5. the week's result, news that came out, a goal reached */
    const wk = S.weeks.find((w) => isObj(w.totals) && num(w.totals.usd) != null), end = wk && isDay(wk.key) ? addDays(wk.key, 4) : ''; if (wk && wk.complete && end >= since && end <= S.today) add(70, wk.totals.n ? `The week closed: ${usd(wk.totals.usd, true)} over ${one(wk.totals.n, 'trade')}, ${wk.totals.wins || 0} won.` : 'The week closed with no trades.');
    S.news.filter((e) => e.date >= since && (e.date < S.today || (e.date === S.today && e.time <= S.hm))).slice(0, 2).forEach((e) => add(65, `${news(e.title)} came out ${word(S, e.date) === 'today' ? 'today' : dayName(e.date)}, ${hm12(e.time)} ET.`));
    arr(S.W.goals.ladder).filter((x) => isObj(x) && x.status === 'done' && isDay(x.date) && x.date >= since && x.date <= S.today).slice(0, 2).forEach((x) => add(85, dot(str(x.what, 140))));
    /* 6. what was tested and built for him, in one line each */
    const f = arr(obj(rs).week).concat(arr(obj(rs).findings)).filter((x, i, a) => isObj(x) && isDay(x.d) && x.d >= since && a.findIndex((y) => y.id === x.id) === i), kept = f.filter((x) => x.v === 'kept').length; if (f.length) add(40, `Research: ${one(f.length, 'new result')}, ${kept ? `${kept} kept` : 'none good enough to trade'}.`);
    try { const nw = []; arr(JSON.parse(String(rooms || '').split('/*ROOMS*/')[1].split('/*END ROOMS*/')[0])).forEach((r) => arr(r.items).forEach((i) => { if (i.added && i.added >= since && !HIDDEN.test(i.t)) nw.push(str(i.t, 40)); })); if (nw.length) add(35, `New ${nw.length === 1 ? 'page' : 'pages'}: ${and(nw.slice(0, 3))}${nw.length > 3 ? `, and ${nw.length - 3} more` : ''}.`); } catch (_) { /* no map: the rest */ }
    const nt = arr(S.W.events).filter((e) => e.kind === 'claude_note' && e.t >= t0).map((e) => plainNote(e.text)).find(Boolean); if (nt) add(50, nt);
    const dn = S.P ? S.ph.tasks.filter((t) => t.done && t.doneAt / 1000 >= t0) : []; if (dn.length) { mine(S, 1); add(45, `You finished ${dn.length === 1 ? clip(dn[0].text, 70) : `${dn.length} tasks`}.`); }
    if (!S.files && !L.length) return null;
    const wd = want ? (want === S.today ? 'today' : gap(want, S.today) === 1 ? 'yesterday' : dayName(want)) : old ? `your last visit (${etDay(old.at) === S.today ? 'today' : dayName(etDay(old.at))}, ${hm12(etHm(old.at))})` : 'yesterday';
    L.sort((a, b) => b.w - a.w); const top = L.slice(0, 5).map((x) => x.t), moved = L.some((x) => x.w === 100), out = [];
    out.push(top.length ? `${cap(one(top.length, 'thing'))} that matter${top.length === 1 ? 's' : ''} since ${wd}:` : `Nothing that matters changed since ${wd}.`, ...top);
    if (!moved && arr(S.W.rows).length) { S.acctUsed = true; out.push(!rep || same ? `Accounts: no change${S.W.t0 && !S.W.acct ? `, the numbers are from ${dayName(etDay(S.W.t0 * 1000))}` : ''}.` : `Accounts: the newest report is from ${dayName(etDay(S.W.t0 * 1000))}.`); }
    if (!L.some((x) => x.w === 95)) out.push(pauseLine(S)); 
    return reply(S, 'changed', out, { src: 'The board, the plan, the week review and the research list', links: ['week', 'goals'], follow: ['next', 'due', 'acc'], say: out.filter(Boolean).slice(0, 4).join(' ') });
  }

  /* ---------------------------------------------------------------------------------------------- he speaks first */
  /** -> the one thing worth saying unasked right now, or null. opt.any = true ignores the daily limit (a preview) */
  async function speak(opt) {
    const x = obj(opt), S = x.S || (await load()); if (!S.files && !S.ph.on) return null; const m = mem(), quiet = S.h >= QUIET[0] || S.h < QUIET[1], C = [], add = (w, key, y) => C.push({ w, key, ...y });
    if (quiet) return null;
    for (const c of S.clocks) { const d = gap(S.today, c.date); if (d > 2) continue; const cut = hm24(c.cut), left = d === 0 && cut && S.P ? S.P.toMin(cut) - S.P.toMin(S.hm) : null, step = d === 0 ? (left != null && left <= 180 ? 'last' : 'day') : 'd' + d;
      add(d === 0 ? 100 : 80 - d, `clock:${c.date}:${step}`, { kind: 'deadline', must: d === 0, line: d === 0 ? `${who(c)} today.${c.cut ? ` ${botStart(c.cut, c.date, S.t).line}` : ''}` : `${who(c)} ${by(S, c.date)}.`, why: `${stake(S, c.names, true)}${d === 0 && c.cut ? '' : c.cut ? ` The bot has to be on that day ${botStart(c.cut).by}.` : ' The bot has to be on for it.'}`, ask: 'When do I have to start the bot?', label: 'What do I do?' }); }
    if (S.silent.length) add(99, `silent:${S.silentDay}:${gap(S.silentDay, S.today)}`, { kind: 'deadline', must: true, line: silentLine(S), why: `${silentWhy(S)} ${CLICK}`, ask: 'Is the PC OK?', label: 'Check the PC' });
    const fed = S.fed.filter((x) => x.d >= addDays(S.today, -1) && S.W.paused); if (fed.length) add(83, `fed:${fed[0].d}:${fed.length}`, { kind: 'done', line: fedLine(S, fed), why: 'Nothing more to do for them until then.', ask: 'Any deadlines?', label: 'All deadlines' });
    const a = arr(S.W.rows).find((r) => r.funded); if (a && a.go != null && a.go <= 0) add(95, `payout:${Math.floor(a.bal / 250)}`, { kind: 'payout', line: 'ATLAS can ask for a payout.', why: `It is at ${usd(a.bal, true)}. You ask for it yourself on MFFU's site.`, ask: 'How close is ATLAS to payout?', label: 'Show me' });
    if (S.P) { const f = firstOf(S, S.ph.today, S.P.toHm(S.ph.min)); if (f && f.timed && S.P.toMin(f.s) - S.ph.min <= 60) add(90, `event:${S.ph.today}:${f.s}`, { kind: 'event', own: true, line: dot(clip(f.t, 80)), why: `In ${one(Math.max(1, S.P.toMin(f.s) - S.ph.min), 'minute')}.`, ask: "What's on today?", label: 'My day' }); }
    const b = S.ph.bills[0]; if (b && gap(S.ph.today, b.day) <= 1) add(75, `bill:${b.day}`, { kind: 'bill', own: true, line: `${b.t} is due ${word(S, b.day)}.`, why: b.usd ? `${cents(b.usd)}. It is on your bills list.` : 'It is on your bills list.', ask: 'Any deadlines?', label: 'All deadlines' });
    const old = before(S, ''); if (old) { const bs = {}; arr(old.a).forEach((y) => { bs[y[0]] = y; }); const mv = arr(S.W.rows).map((r) => ({ r, d: bs[r.key] ? r.bal - bs[r.key][2] : 0 })).filter((y) => Math.abs(y.d) >= 25).sort((p, q) => Math.abs(q.d) - Math.abs(p.d)); if (mv[0]) add(85, `moved:${mv[0].r.key}:${Math.round(mv[0].r.bal)}`, { kind: 'change', line: `${mv[0].r.name} moved ${usd(mv[0].d, true)} since your last visit.`, why: `It is at ${usd(mv[0].r.bal)}${mv[0].r.room != null ? ` with ${usd(mv[0].r.room)} of room` : ''}.`, ask: 'What changed since my last visit?', label: 'What changed' }); }
    const e = S.news.find((y) => y.date === S.today && y.time > S.hm); if (e && S.P && S.P.toMin(e.time) - S.P.toMin(S.hm) <= 120 && !S.W.paused) add(70, `news:${e.date}`, { kind: 'news', line: `${news(e.title)} at ${hm12(e.time)} ET.`, why: 'Prices can jump around it.', ask: "What's on this week?", label: 'The week' });
    const wd = new Date(S.today + 'T12:00:00Z').getUTCDay(), sl = slotOf(S.h);
    if (wd === 0 && S.h >= 9) add(55, `week:${S.today}`, { kind: 'week', line: 'Your week is ready.', why: 'What it made, what comes next, in five lines.', ask: 'How was my week?', label: 'Hear it' });
    const day0 = S.ph.today, n = arr(S.ph.late).length + arr(S.ph.due).length;
    if (sl === 'morning') add(50, `brief:${S.today}:am`, { kind: 'morning', own: n > 0, line: n ? `Good morning. ${one(n, 'thing')} on your list today.` : 'Good morning. Nothing is due today.', why: n ? `First: ${dot(clip((S.ph.late[0] || S.ph.due[0]).text, 70))}` : pauseLine(S), ask: 'Brief me on today', label: 'Brief me' });
    if (sl === 'evening' && n) add(50, `brief:${day0}:pm`, { kind: 'evening', own: true, line: `${one(n, 'thing')} not done today.`, why: `${dot(clip((S.ph.late[0] || S.ph.due[0]).text, 70))} Move ${n === 1 ? 'it' : 'them'} or finish ${n === 1 ? 'it' : 'them'} tonight.`, ask: 'Wrap up my day', label: 'Wrap up' });
    const gone = m.n.d === S.today ? m.n.k : 0, ok = C.filter((y) => !m.said[y.key] && !(m.hush[y.key.split(':')[0]] && etDay(m.hush[y.key.split(':')[0]]) === S.today && !(y.must && /:last$/.test(y.key))) && (x.any || gone < MAX_A_DAY || y.must)).sort((p, q) => q.w - p.w)[0]; if (!ok) return null;
    const line = safe(ok.line), why = safe(ok.why); if (HIDDEN.test(line + why)) return null;
    return { key: ok.key, kind: ok.kind, line, why, say: `${line} ${why}`.replace(/ ET\b/g, ''), ask: ok.ask, label: ok.label, voice: true, private: !!ok.own };
  }
  function shown(key) { const m = mem(), t = nowMs(), d = etDay(t); if (!key || m.said[key]) return; m.said[key] = t; m.n = { d, k: (m.n.d === d ? m.n.k : 0) + 1 }; put(m); }
  function hush(key) { if (!key) return; shown(key); const m = mem(); m.hush[String(key).split(':')[0]] = nowMs(); put(m); }

  /* ---------------------------------------------------------------------------------------------- the pack */
  async function tell(kind, text) {
    const S = await load(); let r = null; const k = kind === 'day' ? slotOf(S.h) : kind;
    if (k === 'changed') r = await changed(S, text); else if (k === 'next') r = await next(S); else if (k === 'due') r = due(S); else if (k === 'week') r = week(S); else if (k === 'that') r = that(S, text);
    else if (k === 'night') r = kind === 'day' ? close(S, false) : close(S, true); else if (k === 'evening') r = close(S, false); else r = await briefDay(S, k);
    if (r && k === 'evening' && /^good/i.test(String(text || '').trim())) r.text = 'Good evening.\n' + r.text, r.say = 'Good evening. ' + r.say;
    try { await visit(S); } catch (_) { /* nothing kept */ } return r;
  }
  const match = (text) => !!kindOf(text);
  async function ask(text) { const k = kindOf(text); if (!k) return null; try { return await tell(k, text); } catch (_) { return null; } }
  const Pr = (p) => ({ type: 'object', properties: p, required: [] });
  const defs = [
    { name: 'briefing', description: 'A short briefing from his own files: morning, midday, evening, night (tomorrow first) or week.', step: 'Read your day', parameters: Pr({ kind: { type: 'string', enum: ['now', 'morning', 'midday', 'evening', 'night', 'week'] } }) },
    { name: 'changes_since', description: 'What really changed for him since a day or his last visit: account dollars, deadlines, decisions, results. No system noise.', step: 'Compared with your last visit', parameters: Pr({ since: { type: 'string', description: '"yesterday", a weekday, "this week". Empty = his last visit.' } }) },
    { name: 'best_next_move', description: 'The one best thing to do next and its reason in dollars.', step: 'Ranked what is waiting', parameters: Pr({}) },
    { name: 'coming_deadlines', description: 'Every deadline of the next 10 days, soonest first.', step: 'Checked your deadlines', parameters: Pr({}) }];
  const TOOL = { changed: 'changes_since', next: 'best_next_move', due: 'coming_deadlines' };
  function pick(text) { const k = kindOf(text); if (k) return [TOOL[k] || 'briefing']; const q = N(text), out = []; if (/ (deadlines?|due|forget) /.test(q)) out.push('coming_deadlines'); if (/ (next move|do next|do first|focus|priorit\w+|matters?) /.test(q)) out.push('best_next_move'); if (/ (changed|since) /.test(q)) out.push('changes_since'); if (/ (my day|my week|brief\w*|recap) /.test(q)) out.push('briefing'); return out; }
  async function run(name, args) {
    const a = obj(args), k = name === 'briefing' ? (/^(morning|midday|evening|night|week)$/.test(a.kind) ? a.kind : 'day') : { changes_since: 'changed', best_next_move: 'next', coming_deadlines: 'due' }[name]; if (!k) return { result: { error: 'unknown tool' } };
    let r = null; try { r = await tell(k, k === 'changed' && a.since ? 'since ' + str(a.since, 30) : ''); } catch (_) { r = null; }
    if (!r) return { result: { found: false, note: 'the files could not be read' } }; return { ...r, result: r.private ? { shown: '[shown to him]' } : { text: r.text.slice(0, 1500), from: r.from } };
  }
  return { id: 'watch', defs, pick, run, match, ask, speak, shown, hush, visit: () => visit() };
}
export default createWatchPack;
