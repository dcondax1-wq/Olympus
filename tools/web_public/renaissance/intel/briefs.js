// THE BRIEFINGS of Data (lane d-mind, 2026-12-25): morning, evening, week, month. Rules over W (mind.js) and judge.js, no AI, nothing sent.
//   brief(kind, W, prefs) -> { kind, title, when, head, sections: [{ id, title, items: [{ text, sub, href, src, private, tone }] , more }], minutes, off }
//   kindNow(W)           morning until noon, evening from 5 PM, else the morning one; Sunday evening the week; the 1st the month
//   loadPrefs() / savePrefs(p)   localStorage 'intel.briefs.v1': { order: [ids], off: [ids], long: bool }
//   headline(core?)      one line + the first items for the Data landing (d-core): { kind, title, head, items, href }
import { P, F, gather, arr, num, plural, usd, hours, src, mine, connections, linkWords } from './mind.js';
import * as J from './judge.js';

export const KINDS = [['morning', 'Morning'], ['evening', 'Evening'], ['week', 'Week'], ['month', 'Month']];
export const CATS = [['first', 'What comes first'], ['schedule', 'Schedule'], ['done', 'Work finished'], ['goals', 'Goals'], ['money', 'Money'], ['business', 'Agency'], ['trading', 'Trading'], ['research', 'Research'], ['unusual', 'Unusual'], ['chances', 'Opportunities'], ['stuck', 'What is stuck'], ['olympus', 'Olympus']];
const USE = { morning: ['first', 'schedule', 'trading', 'business', 'money', 'research', 'unusual', 'chances', 'olympus'], evening: ['done', 'first', 'schedule', 'money', 'business', 'trading', 'research', 'unusual', 'olympus'], week: ['done', 'goals', 'stuck', 'money', 'business', 'trading', 'research', 'chances', 'unusual', 'olympus'], month: ['money', 'goals', 'done', 'business', 'trading', 'research', 'stuck', 'chances', 'olympus'] };
const KEY = 'intel.briefs.v1';
export function loadPrefs(st) { try { const x = JSON.parse((st || localStorage).getItem(KEY) || '{}'), ids = CATS.map((c) => c[0]); return { order: arr(x.order).filter((k) => ids.includes(k)), off: arr(x.off).filter((k) => ids.includes(k)), long: x.long === true }; } catch (e) { return { order: [], off: [], long: false }; } }
export function savePrefs(p, st) { try { (st || localStorage).setItem(KEY, JSON.stringify({ order: p.order, off: p.off, long: !!p.long })); return true; } catch (e) { return false; } }
export function kindNow(W) { const d = P.dow(W.today); if (d === 0 && W.min >= 960) return 'week'; if (W.today.slice(8) === '01' && W.min < 960) return 'month'; return W.min >= 1020 || W.min < 180 ? 'evening' : 'morning'; }
const cut = (s, n) => { const t = String(s || ''); return t.length > n ? t.slice(0, n - 1).replace(/[\s,.;:]+\S*$/, '') + '…' : t; };

/** the big releases ahead, from the news calendar (New York time) */
export function releases(W, days) { const to = P.addDays(W.today, days); return arr(W.files.news && W.files.news.events).filter((e) => e && e.date >= W.today && e.date <= to).sort((a, b) => (a.date + a.time < b.date + b.time ? -1 : 1)); }
export function schedule(W, day) {
  const ev = P.expand(W.me.plan.events, day, day).map((e) => ({ at: e.start, text: e.title, end: e.end })), tk = W.me.tasks.filter((t) => !t.done && t.due === day && t.time).map((t) => ({ at: t.time, text: t.text }));
  return [...ev, ...tk].sort((a, b) => (a.at || '00').localeCompare(b.at || '00'));
}
/** how many changes were saved on those days (every one of them), where the event list holds only the ones worth a line */
export const pulseSum = (W, from, to) => arr(W.pulse).reduce((a, d) => a + (d[0] >= from && d[0] <= to ? num(d[1]) || 0 : 0), 0);
/** the ones worth a line first, and not five from one corner */
export function standouts(l, n) { const s = [...l].sort((a, b) => b.w - a.w || b.t - a.t), out = [], per = {}; for (const cap of [1, 2, 99]) for (const e of s) { if (out.length >= n) return out; if (out.includes(e) || (per[e.area] || 0) >= cap) continue; per[e.area] = (per[e.area] || 0) + 1; out.push(e); } return out; }
export function changesSince(W, from, to) { return W.events.filter((e) => e.t >= from && e.t <= (to || W.now)); }

const MAKE = {
  first(W, k) { const out = []; const l = J.priorities(W, W.prefs).slice(0, 4); for (const x of l) out.push({ text: x.title, sub: x.why, href: 'hub.html?id=priorities', private: x.private, src: x.evidence[0], pin: x.pinned }); return { title: k === 'evening' ? 'First tomorrow' : 'What comes first', items: out }; },
  schedule(W, k) {
    const day = k === 'evening' ? P.addDays(W.today, 1) : W.today, s = schedule(W, day), out = s.map((x) => ({ text: x.text, sub: x.at ? `${P.fmtTime(x.at)}${x.end ? ' to ' + P.fmtTime(x.end) : ''}` : 'All day', href: 'planner.html', private: true, src: mine('plan') }));
    if (W.me.has.plan) { const free = P.freeLeft(day, W.me.plan, W.me.tasks, W.min, W.today); if (free) out.push({ text: `${hours(free)} not booked`, sub: s.length ? `Around ${plural(s.length, 'thing')} in the Planner` : 'Nothing is in the Planner', href: 'planner.html', private: true, src: mine('plan') }); }
    for (const e of releases(W, k === 'evening' ? 1 : 0)) if (e.date === day) out.push({ text: `${e.title} at ${P.fmtTime(e.time)} ET`, sub: 'A release that moves NQ', href: 'hubs/calendar.html', src: src(W, 'news') });
    return { title: k === 'evening' ? 'Tomorrow' : 'Today', items: out, none: W.me.has.plan ? 'Nothing is planned.' : 'Your Planner is empty on this phone.' };
  },
  done(W, k) {
    const R = J.rangeOf(k === 'evening' ? 'today' : k === 'week' ? '7d' : '30d', W.today), out = [];
    for (const [id, w] of [['tasks', 'finished'], ['focus', 'of deep work'], ['habits', 'kept']]) { const p = J.period(W, id, R); if (!p || p.now == null) continue; const v = id === 'focus' ? hours(p.now) : plural(p.now, id === 'tasks' ? 'task' : 'habit'), m = J.move(p); out.push({ text: `${v} ${w}`, sub: m ? (m.flat ? `About the same as the ${R.days === 1 ? 'day' : `${R.days} days`} before` : `${m.d > 0 ? 'Up' : 'Down'} from ${id === 'focus' ? hours(p.prev) : p.prev}`) : R.words, href: 'planner.html', private: true, src: mine('plan'), tone: m && !m.flat ? (m.d > 0 ? 'good' : 'bad') : '' }); }
    if (k === 'evening') for (const t of W.me.tasks.filter((x) => x.done && x.doneAt && P.dayOf(new Date(x.doneAt)) === W.today).slice(-3)) out.push({ text: t.text, sub: 'Finished today', href: 'planner.html', private: true, src: mine('plan'), tone: 'good' });
    else for (const w of W.me.plan.wins.filter((x) => x.day >= R.from).slice(-3)) out.push({ text: w.text, sub: `A win, ${P.dayShort(w.day)}`, href: 'planner.html', private: true, src: mine('plan'), tone: 'good' });
    return { title: 'Work finished', items: out, none: 'Nothing is recorded as finished.' };
  },
  goals(W) {
    const st = W.me.plan, T = W.me.tasks, out = [], fin = T.filter((t) => t.done && t.doneAt > W.now - 30 * 864e5), tied = fin.filter((t) => t.goal || (t.project && st.projects.some((p) => p.id === t.project && p.goal)));
    if (fin.length >= 5 && st.goals.length) out.push({ text: `${tied.length} of ${fin.length} finished tasks served a goal`, sub: 'The last 30 days, by the goal set on each task', href: 'planner.html', private: true, src: mine('plan'), tone: tied.length / fin.length < 0.3 ? 'bad' : '' });
    for (const g of st.goals.filter((x) => !x.done && !x.archived).slice(0, 5)) { const p = P.goalProgress(g, { tasks: T, goals: st.goals, fin: W.me.money.goals, paid: F.repo(W.files.truth).paid }), pc = P.goalPace(g, p.pct, W.today); out.push({ text: `${g.title}: ${p.pct == null ? 'no measure yet' : p.pct + '%'}`, sub: pc ? pc.text : p.text, href: 'planner.html', private: true, src: mine('plan'), tone: pc && !pc.ok ? 'bad' : '' }); }
    return { title: 'Goals', items: out, none: 'No goals are in the Planner yet.' };
  },
  money(W, k) {
    const out = [], E = W.me.money, M = F.months(W.files.truth, E, W.now / 1000, 3), cur = M[2], last = M[1], T = todaySum(W);
    if (W.me.has.money) {
      if (k === 'evening' && (T.in || T.out)) out.push({ text: `${usd(T.in)} in, ${usd(T.out)} out today`, sub: 'What you entered', href: 'money.html', private: true, src: mine('money') });
      if (k === 'month' || k === 'week') { out.push({ text: `${usd(cur.net, true)} so far this month`, sub: `${usd(cur.allIn)} in, ${usd(cur.allOut)} out${last.allIn || last.allOut ? `. ${last.label} ended at ${usd(last.net, true)}` : ''}`, href: 'money.html', private: true, src: mine('money'), tone: cur.net < 0 ? 'bad' : 'good' }); if (cur.bizCost || cur.personal) out.push({ text: `Where it went: ${usd(cur.bizCost)} business, ${usd(cur.personal)} personal`, sub: `${usd(cur.subs)} of it is business subscriptions`, href: 'money.html', private: true, src: mine('money') }); }
      for (const b of F.upcoming(E, W.now / 1000, k === 'morning' ? 2 : 7).slice(0, 3)) out.push({ text: `${b.label}: ${usd(b.usd)} ${b.inDays === 0 ? 'today' : b.inDays === 1 ? 'tomorrow' : `on ${P.dayShort(b.due)}`}`, sub: b.kind === 'bill' ? 'A bill' : 'A subscription', href: 'money.html', private: true, src: mine('money') });
    }
    if (k === 'month' && W.files.truth) { const r = F.repo(W.files.truth); if (r.has) out.push({ text: r.paid ? `${usd(r.paid)} in real payouts so far` : 'No trading payout has reached your bank yet', sub: r.feesTotal ? `${usd(r.feesTotal)} spent on accounts so far` : '', href: 'money.html', src: src(W, 'truth') }); }
    return { title: 'Money', items: out, none: W.me.has.money ? 'No money moved.' : 'No money entries on this phone.' };
  },
  business(W, k) {
    const out = [], me = W.me, R = J.rangeOf(k === 'month' ? '30d' : k === 'week' ? '7d' : k === 'evening' ? 'today' : 'yesterday', W.today), c = J.period(W, 'calls', R); if (c && c.now) out.push({ text: plural(c.now, 'sales call') + ' ' + (R.days === 1 ? R.words : `in ${R.words}`), sub: c.prev != null ? `${c.prev} in the time before` : '', href: '../agency/call.html', private: true, src: mine('calls') });
    for (const x of clientsNow(W).slice(0, 3)) out.push({ text: x.title, sub: x.why, href: x.href, private: true, src: x.src, tone: x.tone });
    const act = me.offers.clients.filter((x) => x.active); if (act.length && k !== 'evening') out.push({ text: `${usd(act.reduce((a, x) => a + x.monthly, 0))} a month from ${plural(act.length, 'client')}`, sub: 'Monthly plans you entered', href: '../agency/offers/', private: true, src: mine('offers') });
    return { title: 'Agency', items: out, none: me.has.calls || me.has.crm || me.has.offers ? 'Nothing needs you there.' : 'No client or call is recorded on this phone.' };
  },
  trading(W, k) {
    const out = [], B = W.files.board, D = W.files.dash && W.files.dash.edge; if (W.pause) out.push({ text: `Trading is off until ${P.dayShort(W.pause.until)}`, sub: 'Your decision. Only the keep-alive trades run', href: 'trading.html', src: src(W, 'pause') });
    if (B && arr(B.accounts).length) { const a = arr(B.accounts).filter((x) => x.status === 'live' && num(x.room) != null).sort((x, y) => x.room - y.room)[0]; if (a) out.push({ text: `${a.name} has the least room: ${usd(a.room)}`, sub: 'Simulated money at MFFU. The number is from the last PC report', href: '../board/', src: src(W, 'board') }); }
    if (D && (k === 'week' || k === 'month')) out.push({ text: `LIT's replay is ${String(D.light).toLowerCase()}, ATLAS's is ${String(D.atlas && D.atlas.light || 'unknown').toLowerCase()}`, sub: `For every $1 lost: LIT made $${num(D.now.pf) != null ? D.now.pf.toFixed(2) : '?'}, ATLAS $${D.atlas && num(D.atlas.pf_r40) != null ? D.atlas.pf_r40.toFixed(2) : '?'}, last 40 sessions`, href: 'trading.html', src: src(W, 'dash') });
    const N = arr(W.files.threads && W.files.threads.days).slice(-1)[0]; if (N) out.push({ text: `NQ's last session on file moved ${Math.round(N.h - N.l)} points`, sub: P.dayShort(N.d), href: 'hubs/terrain.html', src: src(W, 'threads') });
    const Ka = W.files.kalshi && W.files.kalshi.live_legs; if (Ka) out.push({ text: `Kalshi on paper: ${usd(Ka.net_usd, true)} after ${Ka.bets} bets`, sub: `${Ka.won} won. Paper only`, href: '../kalshi/', src: src(W, 'kalshi') });
    return { title: 'Trading', items: out };
  },
  research(W, k) {
    const out = researchNews(W, W.now - (k === 'month' ? 30 : k === 'week' ? 7 : 1) * 864e5).slice(0, 4).map((e) => ({ text: e.title, sub: P.dayShort(e.day), href: e.href || 'hubs/brain.html', src: e.src || src(W, 'events') }));
    const L = connections(W).pairs.filter((p) => p.level === 'steady')[0]; if (L) { const w = linkWords(L); out.push({ text: w.line, sub: `${w.size}. Together, not because`, href: 'hub.html?id=connections', private: true, src: mine('plan') }); }
    return { title: 'Research and discoveries', items: out, none: 'Nothing new on file.' };
  },
  unusual(W) { const a = J.anomalies(W); return { title: 'Unusual', items: a.items.map((x) => ({ text: x.title, sub: x.why, href: 'hub.html?id=anomalies', private: x.private, src: x.evidence[0], tone: x.tone === 'bad' ? 'bad' : '' })), none: a.checked ? `${plural(a.checked, 'check')} made, nothing out of the ordinary.` : 'Not enough days on file to say.' }; },
  chances(W) { return { title: 'Opportunities', items: J.opportunities(W).slice(0, 4).map((x) => ({ text: x.title, sub: `${x.benefit}. ${x.unsure}`, href: 'hub.html?id=opportunity-radar', private: x.private, src: x.evidence[0] })), none: 'Nothing stands out.' }; },
  stuck(W) { return { title: 'What is stuck', items: J.bottlenecks(W).filter((x) => !x.chosen).slice(0, 4).map((x) => ({ text: x.title, sub: x.next, href: 'hub.html?id=bottlenecks', private: x.private, src: x.evidence[0] })), none: 'Nothing is stuck.' }; },
  olympus(W, k) { const n = k === 'month' ? 30 : k === 'week' ? 7 : 1, l = standouts(changesSince(W, W.now - n * 864e5), 3), all = Math.max(l.length, pulseSum(W, P.addDays(W.today, 1 - n), W.today)); return { title: 'Olympus', items: l.length ? [{ text: `${plural(all, 'change')} saved ${n === 1 ? 'today' : `in ${n} days`}`, sub: cut(l[0].title, 110), href: 'data.html', src: src(W, 'events') }, ...l.slice(1, 3).map((e) => ({ text: cut(e.title, 110), sub: P.dayShort(e.day), href: e.href || 'data.html', src: src(W, 'events') }))] : [], none: 'No change on file.' }; },
};
export function todaySum(W, day) { const d = day || W.today, s = (l) => l.filter((x) => x.date === d).reduce((a, x) => a + x.usd, 0); return { in: s(W.me.money.income), out: s(W.me.money.spend) }; }
export function researchNews(W, from) {
  const out = W.events.filter((e) => e.t >= from && /^(research|discovery)$/.test(e.kind) && (e.src !== 'Project history' || /\b(nq|backtest|strateg|edge|sessions?|trades?|hypoth|kalshi|lit|atlas|sweep|bars|contracts?|odds|r a day)/i.test(e.title))).map((e) => ({ ...e, src: src(W, 'events') }));
  for (const x of arr(W.files.research && W.files.research.items)) { const t = Date.parse((x.date || '') + 'T17:00:00Z'); if (Number.isFinite(t) && t >= from) out.push({ t, day: x.date, title: cut(x.title, 110), href: x.url || 'hubs/brain.html', src: src(W, 'research') }); }
  return out.sort((a, b) => b.t - a.t);
}
/** clients and leads that need him, with the evidence: late invoices, call-backs due, warm leads left alone */
export function clientsNow(W) {
  const me = W.me, out = [], O = '../agency/offers/';
  for (const i of me.offers.invoices.filter((x) => !x.paid && x.due && x.due < W.today).sort((a, b) => a.due.localeCompare(b.due))) out.push({ title: `${i.client} owes ${usd(i.amount)}`, why: `Due ${P.dayShort(i.due)}, ${plural(P.daysBetween(i.due, W.today), 'day')} late`, href: O, src: mine('offers'), tone: 'bad', s: 50 + P.daysBetween(i.due, W.today) });
  for (const [id, e] of Object.entries(me.crm.leads)) if (e.stage === 'callback' && e.callback && e.callback <= W.today) { const L = me.calls.leads.find((x) => x.id === id); out.push({ title: `${(L && L.name) || 'A lead'} expects a call`, why: `Call-back ${P.dayShort(e.callback)}`, href: 'agency.html', src: mine('crm'), s: 40 }); }
  for (const o of J.opportunities(W)) if (/^warm:/.test(o.id)) out.push({ title: o.title, why: o.why, href: o.href, src: o.evidence[0], s: 35 });
  return out.sort((a, b) => b.s - a.s);
}

export function brief(kind, W, prefs) {
  const k = MAKE && USE[kind] ? kind : kindNow(W), p = prefs || { order: [], off: [], long: false }, ids = USE[k].filter((x) => !p.off.includes(x));
  ids.sort((a, b) => { const x = p.order.indexOf(a), y = p.order.indexOf(b); return (x < 0 ? 99 : x) - (y < 0 ? 99 : y); });
  const S = ids.map((id, i) => { let s; try { s = MAKE[id](W, k); } catch (e) { s = { title: (CATS.find((c) => c[0] === id) || [0, id])[1], items: [], none: 'This part could not be read.' }; } const max = p.long ? 6 : i < 3 ? 4 : 2; return { id, title: s.title, items: s.items.slice(0, max), more: Math.max(0, s.items.length - max), none: s.none || 'Nothing to report.' }; });
  const full = S.filter((s) => s.items.length), empty = S.filter((s) => !s.items.length), words = full.map((s) => s.title + ' ' + s.items.map((i) => i.text + ' ' + (i.sub || '')).join(' ')).join(' ').split(/\s+/).length;
  const d = P.dayLong(W.today), title = k === 'morning' ? 'Morning briefing' : k === 'evening' ? 'Evening briefing' : k === 'week' ? 'Week briefing' : 'Month briefing', when = k === 'week' ? `${P.dayShort(P.addDays(W.today, -7))} to ${P.dayShort(P.addDays(W.today, -1))}` : k === 'month' ? `${P.dayShort(P.addDays(W.today, -30))} to ${P.dayShort(P.addDays(W.today, -1))}` : d;
  return { kind: k, title, when, head: headOf(k, W, S), sections: full, empty, off: USE[k].filter((x) => p.off.includes(x)), minutes: Math.max(1, Math.round(words / 200)), words };
}
function headOf(k, W, S) {
  const f = (id) => { const s = S.find((x) => x.id === id); return s ? s.items : []; }, top = J.priorities(W, W.prefs)[0], today = schedule(W, W.today).length;
  if (k === 'morning') return `${today ? `${plural(today, 'thing')} on today.` : W.me.has.plan ? 'An open day.' : ''} ${top ? `First: ${cut(top.title, 80)}.` : 'Nothing is pressing.'}`.trim();
  if (k === 'evening') { const p = J.todayOf(W, 'tasks'); return `${p ? `You finished ${plural(p, 'task')} today.` : p === 0 ? 'No task was ticked off today.' : ''} ${top ? `Tomorrow starts with: ${cut(top.title, 80)}.` : 'Nothing is left over.'}`.trim(); }
  const E = J.executive(W, k === 'week' ? '7d' : '30d', W.prefs); return E.head;
}
export async function headline(core) { const W = await gather({ core }); W.prefs = mindPrefs(); const b = brief(kindNow(W), W, loadPrefs()); return { kind: b.kind, title: b.title, head: b.head, items: b.sections.flatMap((s) => s.items.slice(0, 1).map((i) => ({ ...i, area: s.title }))).slice(0, 4), href: 'hub.html?id=briefings', any: W.me.any }; }

/** what the Data landing and any other page asks for: { title, lead, items: [{ tone, title, text, href, why, metric }] }. Links are full addresses */
export async function make(kind, core) {
  const W = await gather({ core }); W.prefs = mindPrefs(); const b = brief(kind === 'now' ? kindNow(W) : kind, W, loadPrefs()), url = (u) => (u ? new URL(u, new URL('../', import.meta.url)).href : '');
  return { title: b.title, lead: b.head, when: b.when, minutes: b.minutes, href: url(`hub.html?id=briefings&brief=${b.kind}`), items: b.sections.flatMap((s) => s.items.slice(0, kind === 'now' ? 1 : 3).map((i) => ({ tone: i.tone || '', title: i.text, text: i.sub || '', href: url(i.href), why: s.title, metric: '', private: !!i.private }))) };
}
export default { make };

/* his own say over the priority engine: pins, "not today", weights. This phone only */
const MKEY = 'intel.mind.v1';
export function mindPrefs(st) { try { const x = JSON.parse((st || localStorage).getItem(MKEY) || '{}'), o = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {}); return { pins: o(x.pins), snooze: o(x.snooze), weights: o(x.weights), tried: o(x.tried) }; } catch (e) { return { pins: {}, snooze: {}, weights: {}, tried: {} }; } }
export function saveMind(p, st) { try { (st || localStorage).setItem(MKEY, JSON.stringify(p)); return true; } catch (e) { return false; } }
