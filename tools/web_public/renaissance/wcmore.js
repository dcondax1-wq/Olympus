/* THE PLANNER: More (wc-depts 2026-12-14, restyled night 12-17). A clean grouped list of the twelve departments (icon, name, a small live count, one line);
 * each one its own page under #more/<id>, never all on one screen:
 *   calendar  projects  focus  habits          plan and execute (plancal.js, wcgoals.js, planlife.js)
 *   finance   opportunities  decisions         money and business: his savings goals (fincore.js), the REAL payout goals from the live PC
 *                                              report (ren-live.js), the real payouts (money/truth.json), the real Decide cards (business/decisions.json)
 *   reviews   notes  analytics  growth         reflect and grow: reviews, notes, numbers computed only from his entries, skills / books log
 *   settings                                  day hours, week start, backup / export / import of EVERY planner key, the data sources
 * His new lists (decision log, opportunities, development) live in 'ren.planner.exec' (wctasks.js exec(), wccore.js normExec).
 * No sample data: every empty page is a finished empty state with its add button. Text only (textContent), never HTML from data. */
import * as C from './plancore.js?v=6';
import * as W from './wccore.js?v=1';
import * as F from './fincore.js?v=1';
import { A, h, clear, now, load, save, commit, snap, sheet, closeAll, repaintSheet, toast, field, select, textSheet, slot } from './planui.js?v=9';
import { renderCal, econInfo } from './plancal.js?v=11';
import { renderFocus, renderHabits, renderReview } from './planlife.js?v=9';
import { renderProjects } from './wcgoals.js?v=7';
import { wico, panel, check, wbar, chip, meta, wbtn, empty, tabs, page, money0, money2, exec, saveExec, execCommit, execSnap, setExec, dropExecCache, go } from './wctasks.js?v=7';

const botName = () => (window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
const T0 = () => now();
const ws = (day) => C.weekStart(day);

/* ------------------------------------------------------------------ the twelve departments */
export const DEPT_TITLES = { calendar: 'Calendar', projects: 'Projects', focus: 'Focus', habits: 'Habits', finance: 'Financial Goals', notes: 'Notes', decisions: 'Decisions',
  reviews: 'Reviews', opportunities: 'Opportunities', analytics: 'Analytics', growth: 'Personal Development', settings: 'Settings' };
export const DEPT_SUBS = { calendar: 'Day · 3 days · Week · Month · Agenda', projects: 'Outcomes with steps', focus: 'One task, one timer', habits: 'Small things, kept up',
  finance: 'Savings and payout goals', notes: 'Ideas and references', decisions: 'Open questions and your log', reviews: 'Daily and weekly reflection',
  opportunities: 'Your pipeline', analytics: 'From your own entries', growth: 'Skills, courses, books', settings: 'Your day, backup, data' };
const META = {
  calendar: ['calendar', 'Every event, deadline and the economic news'], projects: ['folder', 'Milestones, board, decisions, risks, budget'], focus: ['timer', 'A timer on one task; the week counts finished work'],
  habits: ['leaf', 'Daily or weekly, gentle runs; pick what Week shows'], finance: ['coin', 'Savings goals and the real payout goals'], opportunities: ['bulb', 'Value, chance, stage, next step'],
  decisions: ['scale', 'The open Decide cards and your decision log'], reviews: ['pen', 'Daily, weekly, morning and evening'], notes: ['note', 'Quick notes with tags'],
  analytics: ['chart', 'Done per week, on time, focus, habits, goals'], growth: ['book', 'Skills, courses and books with progress'], settings: ['gear', 'Day hours, backup, import, data sources'],
};
const GROUPS = [['Plan and execute', ['calendar', 'projects', 'focus', 'habits']], ['Money and business', ['finance', 'opportunities', 'decisions']],
  ['Reflect and grow', ['reviews', 'notes', 'analytics', 'growth']], ['System', ['settings']]];

/** the small live count of each department (only from his entries and the real sources) */
function count(id, T) {
  const E = exec();
  switch (id) {
    case 'calendar': { const n = C.expand(A.st.events, ws(T.day), C.addDays(ws(T.day), 6)).length; return n ? `${n} this week` : ''; }
    case 'projects': { const n = A.st.projects.filter((p) => p.status === 'active').length; return n ? `${n} active` : ''; }
    case 'focus': { const w = C.focusWeek(A.st.focus, A.tasks, T.day); return A.st.timer ? 'running' : w.mins ? C.fmtDurS(w.mins) + ' this week' : ''; }
    case 'habits': { const H = A.st.habits.filter((x) => !x.archived); if (!H.length) return ''; const d = H.filter((x) => A.st.habitLog[T.day] && A.st.habitLog[T.day][x.id]).length; return `${d} / ${H.length} today`; }
    case 'finance': { const r = W.payoutRows(A.M, botName()).find((x) => x.key === 'atlas'); return r && r.toGo != null ? (r.toGo > 0 ? `${money0(r.toGo)} to payout` : 'payout ready') : A.fin.length ? `${A.fin.length} goal${A.fin.length === 1 ? '' : 's'}` : ''; }
    case 'opportunities': { const s = W.oppStats(E.opps, T.day); return s.open ? `${s.open} open` : ''; }
    case 'decisions': { const r = repoDec(); const mine = E.decisions.filter((d) => d.status === 'open').length + W.decisionsDue(E.decisions, T.day).length; const n = (r ? r.open : 0) + mine; return n ? `${n} open` : ''; }
    case 'reviews': { const w = A.st.reviews.some((r) => r.kind === 'weekly' && r.day === ws(T.day)); return w ? 'week saved' : ''; }
    case 'notes': return A.st.notes.length ? String(A.st.notes.length) : '';
    case 'analytics': { const n = A.tasks.filter((t) => t.done && t.doneAt && W.dayOfMs(t.doneAt) >= ws(T.day)).length; return n ? `${n} done this week` : ''; }
    case 'growth': { const n = E.dev.filter((x) => x.status === 'active').length; return n ? `${n} active` : ''; }
    default: return '';   // settings: nothing to count
  }
}
export function renderMore(root) {
  root = page(root, 'wd-more');
  root.appendChild(slot('more-top'));
  const T = T0();
  for (const [g, ids] of GROUPS) {
    const p = panel({ title: g, cls: 'wd-grp-p' });
    p.appendChild(h('ul', { class: 'wc-list wd-depts' }, ids.map((id) => {
      const n = count(id, T);
      return h('li', {}, h('button', { type: 'button', class: 'wc-row wd-dept', 'data-dept': id, onclick: () => go('more/' + id) },
        h('span', { class: 'wd-dico' }, wico(META[id][0])),
        h('span', { class: 'main' }, h('span', { class: 'wd-dt' }, h('span', { class: 't b', text: DEPT_TITLES[id] }), n ? chip(n, 'blue') : null), meta(META[id][1])),
        wico('chev-r')));
    })));
    root.appendChild(p);
  }
}

/* ------------------------------------------------------------------ shared bits */
const sec = (o, ...kids) => panel(o, ...kids);
const row = (main, right, cls, onclick) => h('li', { class: 'wc-row' + (cls ? ' ' + cls : '') }, onclick ? h('button', { type: 'button', class: 'main', onclick }, main) : h('div', { class: 'main' }, main), right || null);
const t1 = (text, b) => h('span', { class: 't' + (b ? ' b' : ''), text });
const src = (text) => h('p', { class: 'wc-src', text });
const acts = (...kids) => h('div', { class: 'wd-acts' }, kids);
const usdIn = (v) => { const n = Number(String(v || '').replace(/[$,\s]/g, '')); return v !== '' && v != null && Number.isFinite(n) && n >= 0 ? Math.round(n * 100) / 100 : null; };
const pctIn = (v) => { const n = Number(String(v || '').replace(/[%\s]/g, '')); return v !== '' && v != null && Number.isFinite(n) ? Math.max(0, Math.min(100, Math.round(n))) : null; };
const dayIn = (v) => (C.validDay(v) ? v : '');

/* the repo's Decide cards: from the live model (ren-live.js loads business/decisions.json), else fetched once here */
let decRaw = null, decAsked = false, decFailed = false;
/* the shell repaints Weekly / Daily / Goals when the live report lands; the More pages that show it (the hub counts, Financial Goals,
   Decisions, Settings' sources) repaint here, only when nothing is being typed or edited */
try { addEventListener('ren:data', () => { if (A.route === 'more' && !document.querySelector('#sheet[open]') && !(document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))) A.render(); }); } catch (e) { /* no window */ }
function repoDec() {
  const j = (A.M && A.M.src && A.M.src.dec) || decRaw;
  if (!j && !decAsked) {
    decAsked = true;
    const done = (x) => { if (x) decRaw = x; else decFailed = true; if (A.route === 'more' && !document.querySelector('#sheet[open]')) A.render(); };
    fetch('../business/decisions.json?t=' + Math.floor(Date.now() / 6e5), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).then((x) => done(x && typeof x === 'object' ? x : null)).catch(() => done(null));   // offline: the page says so
  }
  return j ? W.repoDecisions(j) : null;
}

/* ------------------------------------------------------------------ Calendar, Projects, Focus, Habits, Reviews (the restyled older views) */
function deptCalendar(root) { renderCal(page(root, 'wd-cal'), { bare: true }); }
function deptProjects(root) { renderProjects(root); }
function deptFocus(root) { renderFocus(page(root, 'wd-focus'), { bare: true }); }
function deptHabits(root) {
  const box = page(root, 'wd-habits'), T = T0(), H = A.st.habits.filter((x) => !x.archived), mon = ws(T.day);
  renderHabits(box, { bare: true });
  if (!H.length) return;
  const shown = C.habitsShownFor(A.st, mon), pick = new Set(shown == null ? H.slice(0, 4).map((x) => x.id) : shown);
  const set = (id) => {
    const next = H.filter((x) => (x.id === id ? !pick.has(id) : pick.has(x.id))).map((x) => x.id);
    if (next.length > 6) { toast('The Week page shows up to 6 habits'); return; }
    C.weekRef(A.st, mon).habitsShown = next; commit(next.length ? `The Week page shows ${next.length} habit${next.length === 1 ? '' : 's'}` : 'The Week page shows no habits');
  };
  box.insertBefore(sec({ title: 'Shown on Week', icon: 'grid', note: `${pick.size} of ${H.length}` },
    h('ul', { class: 'wc-list' }, H.map((x) => { const s = C.habitStats(x, A.st.habitLog, T.day); return h('li', { class: 'wc-row' }, check(pick.has(x.id), (pick.has(x.id) ? 'Hide from the Week page: ' : 'Show on the Week page: ') + x.name, () => set(x.id)),
      h('div', { class: 'main' }, t1(x.name), meta(`${s.week} of ${s.target} this week${shown == null ? '' : ''}`))); })),
    src(shown == null ? 'Not chosen yet: the Week page shows the first four. Tick the ones that matter; the choice carries into the next weeks.' : 'Your choice for this week (it carries into the next weeks until you change it).')), box.children[1] || null);
}
function deptReviews(root) { renderReview(page(root, 'wd-rev'), { bare: true }); }

/* ------------------------------------------------------------------ Financial Goals */
function finEdit(id) {
  const E = F.load(), g = id ? E.goals.find((x) => x.id === id) : null;
  textSheet(g ? 'Savings goal' : 'New savings goal', [
    { k: 'label', label: 'Goal', value: g ? g.label : '', placeholder: 'e.g. Emergency fund', max: 80 },
    { k: 'target', label: 'Target $', value: g && g.target != null ? String(g.target) : '', placeholder: '5000', max: 12 },
    { k: 'saved', label: 'Saved so far $', value: g && g.saved != null ? String(g.saved) : '', placeholder: '0', max: 12 }], (v) => {
    const label = C.clip(v.label, 80), target = usdIn(v.target), saved = usdIn(v.saved) || 0;
    if (!label || !target) { toast('A name and a target $ are needed'); return false; }
    const E2 = F.load();   // read fresh: Money may have changed it
    if (g) { const x = E2.goals.find((y) => y.id === g.id); if (x) Object.assign(x, { label, target, saved }); } else E2.goals.push({ id: F.newId(), label, target, saved });
    if (!F.save(E2)) { toast('Could not save on this phone'); return false; }
    A.fin = F.load().goals; A.render(); toast(g ? 'Saved' : 'Savings goal added');
    return true;
  }, { lead: 'Saved in your Money entries on this phone (the Money page shows the same goals).', extra: g ? wbtn('Delete', () => { const E2 = F.load(); E2.goals = E2.goals.filter((y) => y.id !== g.id); F.save(E2); A.fin = F.load().goals; closeAll(); A.render(); toast('Savings goal deleted'); }, 'danger') : null });
}
function deptFinance(root) {
  root = page(root, 'wd-fin');
  const T = T0(), M = A.M, rows = W.payoutRows(M, botName());
  /* trading payout goals, live */
  const tp = sec({ title: 'Trading payout goals', icon: 'trend', note: M ? 'live' : '' });
  if (!M) tp.appendChild(empty(null, 'Waiting for the PC report.', null, 'The funded account’s distance to its first MFFU payout and each eval’s distance to passing show here once the live report loads.'));
  else if (!rows.length) tp.appendChild(empty(null, 'No account numbers in the PC report yet.'));
  else tp.appendChild(h('ul', { class: 'wc-list' }, rows.map((r) => h('li', { class: 'wc-row wd-fr' }, h('div', { class: 'main' },
    h('span', { class: 'wd-ar' }, t1(r.name, true), h('span', { class: 'r tnum', text: r.pct == null ? '—' : r.pct + '%' })),
    wbar(r.pct || 0, r.name, r.toGo === 0 ? 'green' : ''),
    meta(r.toGo == null ? 'No profit figure in the report' : r.toGo > 0 ? `${money0(r.toGo)} ${r.word} · ${money0(Math.max(0, r.profit || 0))} of ${money0(r.goal)}` : `${r.word} · ${money0(r.profit)} of ${money0(r.goal)}`, 'tnum'))))));
  tp.appendChild(src('From the live PC report (simulated MFFU accounts: a funded account starts at $0, so its profit is its balance). Not cash until a payout is paid.'));
  root.appendChild(tp);
  /* real money: the buckets of money/truth.json, never added together */
  const mo = M && M.money;
  const rm = sec({ title: 'Real money', icon: 'coin', note: mo && mo.asof ? 'built ' + new Date(mo.asof * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : '' });
  if (!mo || !mo.has) rm.appendChild(empty(null, M ? 'The money file is not loaded yet.' : 'Waiting for the money file.', null, 'Payouts that reached the bank and what the evals cost show here once money/truth.json loads.'));
  else rm.appendChild(h('div', { class: 'wc-metrics wd-met' },
    h('div', {}, h('b', { class: 'tnum', text: money0(mo.paid) }), h('span', { text: 'Paid out (cash)' })),
    h('div', {}, h('b', { class: 'tnum', text: money0(mo.spent) }), h('span', { text: 'Spent on evals' })),
    h('div', {}, h('b', { class: 'tnum', text: money0(mo.net) }), h('span', { text: 'Net' }))));
  if (mo && mo.has) rm.appendChild(src(`From money/truth.json${mo.old ? ' (older than usual: the PC has not rebuilt it lately)' : ''}. Three separate buckets, never added together; simulated profit is not in them.`));
  root.appendChild(rm);
  /* his savings goals (fincore, the Money page's entries) */
  const fin = A.fin || [];
  const sv = sec({ title: 'Savings goals', icon: 'target', note: fin.length ? String(fin.length) : '', right: wbtn('+ Add', () => finEdit(null), 'ghost sm') });
  if (!fin.length) sv.appendChild(empty(null, 'No savings goals yet.', ['Add a savings goal', () => finEdit(null)], 'An emergency fund, a tax pot, a purchase: a target $ and what you have saved.'));
  else sv.appendChild(h('ul', { class: 'wc-list' }, fin.map((g) => { const pct = g.target ? Math.min(100, Math.round(((g.saved || 0) / g.target) * 100)) : 0; return h('li', { class: 'wc-row wd-fr' },
    h('button', { type: 'button', class: 'main', onclick: () => finEdit(g.id) }, h('span', { class: 'wd-ar' }, t1(g.label, true), h('span', { class: 'r tnum', text: pct + '%' })), wbar(pct, g.label, pct >= 100 ? 'green' : ''),
      meta(`${money2(g.saved || 0)} of ${money2(g.target)}${g.target > (g.saved || 0) ? ' · ' + money2(g.target - (g.saved || 0)) + ' to go' : ' · reached'}`, 'tnum'))); })));
  sv.appendChild(src('Entered by you, saved in your Money entries on this phone.'));
  root.appendChild(sv);
  /* money goals in his goal tree */
  const G = A.st.goals.filter((g) => !g.archived && !g.done && /^(money|payouts|acct:)/.test(g.metric));
  if (G.length) {
    const ctx = { tasks: A.tasks, goals: A.st.goals, fin: A.fin, paid: A.paid, accts: { lit: M && M.lit, atlas: M && M.atlas } };
    root.appendChild(sec({ title: 'Money goals in your goal tree', icon: 'layers', note: String(G.length) }, h('ul', { class: 'wc-list' }, G.map((g) => { const p = C.goalProgress(g, ctx); return h('li', { class: 'wc-row' },
      h('button', { type: 'button', class: 'main', onclick: () => A.openGoal && A.openGoal(g.id) }, h('span', { class: 'wd-ar' }, t1(g.title, true), h('span', { class: 'r tnum', text: p.pct == null ? '—' : p.pct + '%' })), wbar(p.pct || 0, g.title), meta(p.text))); }))));
  }
}

/* ------------------------------------------------------------------ Decisions: the real Decide cards (read only) + his own log */
function decEdit(id) {
  const E = exec(), d = id ? E.decisions.find((x) => x.id === id) : null, T = T0();
  sheet(d ? 'Decision' : 'New decision', (b) => {
    const q = h('textarea', { rows: '2', maxlength: '160', 'aria-label': 'Question', placeholder: 'What are you deciding?', value: d ? d.q : '' });
    const opts = h('textarea', { rows: '3', maxlength: '500', 'aria-label': 'Options', placeholder: 'One option per line', value: d ? d.options.join('\n') : '' });
    const ch = h('input', { type: 'text', maxlength: '80', 'aria-label': 'Chosen', placeholder: 'Leave empty while it is open', value: d ? d.chosen : '' });
    const why = h('textarea', { rows: '3', maxlength: '800', 'aria-label': 'Why', placeholder: 'The reason you will want to remember', value: d ? d.why : '' });
    const rv = h('input', { type: 'date', 'aria-label': 'Review date', value: d ? d.review : C.addDays(T.day, 30) });
    const out = h('textarea', { rows: '2', maxlength: '800', 'aria-label': 'How it turned out', placeholder: 'After the review: how did it turn out?', value: d ? d.outcome : '' });
    b.append(field('Question', q), field('Options', opts), field('Chosen', ch), field('Why', why), field('Review on', rv));
    if (d && d.chosen) b.appendChild(field('How it turned out', out));
    const saveIt = (reviewed) => {
      const x = W.normDecision({ id: d ? d.id : '', q: q.value, options: opts.value.split('\n'), chosen: ch.value, why: why.value, review: rv.value, outcome: out.value,
        decided: ch.value.trim() ? (d && d.decided) || T.day : '', created: d ? d.created : T.day, status: reviewed ? 'reviewed' : d && d.status === 'reviewed' && ch.value.trim() ? 'reviewed' : ch.value.trim() ? 'decided' : 'open' });
      if (!x) { q.focus(); toast('Write the question'); return; }
      const u = execSnap();
      if (d) Object.assign(d, x); else { if (E.decisions.length >= W.CAPS.decisions) E.decisions.shift(); E.decisions.push(x); }
      closeAll(); execCommit(reviewed ? 'Marked reviewed' : 'Decision saved', u);
    };
    b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Save', () => saveIt(false)), d && d.chosen && d.status !== 'reviewed' ? wbtn('Reviewed', () => saveIt(true), 'soft') : null,
      d ? wbtn('Delete', () => { const u = execSnap(); E.decisions = E.decisions.filter((y) => y.id !== d.id); closeAll(); execCommit('Decision deleted', u); }, 'danger') : null));
  });
}
let decAll = false;
function deptDecisions(root) {
  root = page(root, 'wd-dec');
  const T = T0(), E = exec(), R = repoDec();
  const rp = sec({ title: 'Decide cards', icon: 'scale', note: R ? `${R.open} open` : '' });
  if (!R && decFailed) rp.appendChild(empty(null, 'The Decide cards did not load.', null, 'business/decisions.json could not be read (offline?). They show here, read only, once it loads. Your own log below works without it.'));
  else if (!R) rp.appendChild(empty(null, 'Loading the Decide cards…', null, 'The open questions Claude keeps for you show here, read only.'));
  else if (!R.live.length) rp.appendChild(empty(null, 'No open Decide cards.', null, `${R.answered} answered or replaced.`));
  else rp.appendChild(h('ul', { class: 'wc-list' }, R.live.slice(0, decAll ? 40 : 5).map((d) => h('li', { class: 'wc-row wd-dc' }, h('div', { class: 'main' }, t1(d.q),
    h('span', { class: 'wd-tm' }, chip(d.status === 'open' ? 'Open' : d.status === 'waiting' ? 'Waiting' : 'Later', d.status === 'open' ? 'blue' : 'line'),
      d.rec ? meta('Recommended: ' + d.rec) : null, d.usd != null ? meta(`${d.usd >= 0 ? '+' : '−'}$${Math.abs(Math.round(d.usd)).toLocaleString('en-US')} a month`, 'tnum') : null,
      d.added ? meta('since ' + W.md(d.added, T.day)) : null))))));
  if (R && R.live.length > 5) rp.appendChild(h('button', { type: 'button', class: 'wc-more', 'aria-expanded': String(decAll), onclick: () => { decAll = !decAll; A.render(); } }, decAll ? 'Show the first 5' : `Show all ${R.live.length}`, wico(decAll ? 'chev-r' : 'chev-d', 'sm')));
  if (R) rp.appendChild(h('a', { class: 'wc-more', href: '../business/plan.html#decide' }, 'Answer on the Decide card', wico('chev-r', 'sm')));
  if (R) rp.appendChild(src(`Read only, from business/decisions.json${R.updated ? ' (updated ' + W.md(R.updated, T.day) + ')' : ''}. ${R.answered} answered or replaced cards are not listed.`));
  root.appendChild(rp);
  /* his log */
  const due = W.decisionsDue(E.decisions, T.day), L = E.decisions.slice().sort((a, b) => ({ open: 0, decided: 1, reviewed: 2 }[a.status] - { open: 0, decided: 1, reviewed: 2 }[b.status]) || (b.decided || b.created || '').localeCompare(a.decided || a.created || ''));
  const lg = sec({ title: 'My decision log', icon: 'pen', note: L.length ? String(L.length) : '', right: wbtn('+ New', () => decEdit(null), 'ghost sm') });
  if (!L.length) lg.appendChild(empty(null, 'No decisions logged yet.', ['Log a decision', () => decEdit(null)], 'Question, options, what you chose and why, and a date to look back at it.'));
  else lg.appendChild(h('ul', { class: 'wc-list' }, L.map((d) => { const isDue = due.includes(d); return row([t1(d.q, true),
    d.chosen ? meta('Chose: ' + d.chosen + (d.why ? ' · ' + d.why.split('\n')[0].slice(0, 90) : '')) : meta(d.options.length ? 'Options: ' + d.options.join(' / ') : 'Open'),
    h('span', { class: 'wd-tm' }, chip(isDue ? 'Review due' : d.status === 'open' ? 'Open' : d.status === 'reviewed' ? 'Reviewed' : 'Decided', isDue ? 'amber' : d.status === 'reviewed' ? 'green' : d.status === 'open' ? 'blue' : 'line'),
      d.review && d.status !== 'reviewed' ? meta('review ' + W.md(d.review, T.day)) : null)], null, '', () => decEdit(d.id)); })));
  root.appendChild(lg);
}

/* ------------------------------------------------------------------ Opportunities */
let oppView = 'open';
function oppEdit(id) {
  const E = exec(), o = id ? E.opps.find((x) => x.id === id) : null, T = T0();
  sheet(o ? 'Opportunity' : 'New opportunity', (b) => {
    const t = h('input', { type: 'text', maxlength: '160', 'aria-label': 'Opportunity', placeholder: 'e.g. Website build for a local gym', value: o ? o.title : '', style: 'font-size:17px' });
    const val = h('input', { type: 'text', inputmode: 'decimal', maxlength: '12', 'aria-label': 'Value $', placeholder: '$', value: o && o.value != null ? String(o.value) : '' });
    const ch = h('input', { type: 'text', inputmode: 'numeric', maxlength: '4', 'aria-label': 'Chance %', placeholder: '%', value: o && o.chance != null ? String(o.chance) : '' });
    const st = select(W.OPP_STAGES, o ? o.stage : 'lead', null, { 'aria-label': 'Stage' });
    const nx = h('input', { type: 'text', maxlength: '160', 'aria-label': 'Next step', placeholder: 'The very next step', value: o ? o.next : '' });
    const du = h('input', { type: 'date', 'aria-label': 'Due', value: o ? o.due : '' });
    const who = h('input', { type: 'text', maxlength: '80', 'aria-label': 'Who', placeholder: 'Contact or company', value: o ? o.who : '' });
    const note = h('textarea', { rows: '3', maxlength: '1500', 'aria-label': 'Notes', value: o ? o.note : '' });
    b.append(t, h('div', { class: 'f2' }, field('Value $', val), field('Chance %', ch)), h('div', { class: 'f2' }, field('Stage', st), field('Next step due', du)), field('Next step', nx), field('Who', who), field('Notes', note));
    b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Save', () => {
      const closing = ['won', 'lost'].includes(st.value);
      const x = W.normOpp({ id: o ? o.id : '', title: t.value, value: usdIn(val.value), chance: pctIn(ch.value), stage: st.value, next: nx.value, due: dayIn(du.value), who: who.value, note: note.value,
        created: o ? o.created : T.day, closed: closing ? (o && o.closed) || T.day : '' });
      if (!x) { t.focus(); toast('Name the opportunity'); return; }
      const u = execSnap();
      if (o) Object.assign(o, x); else { if (E.opps.length >= W.CAPS.opps) E.opps.shift(); E.opps.push(x); }
      closeAll(); execCommit('Saved', u);
    }), o ? wbtn('Delete', () => { const u = execSnap(); E.opps = E.opps.filter((y) => y.id !== o.id); closeAll(); execCommit('Deleted', u); }, 'danger') : null));
    setTimeout(() => { if (!o) t.focus(); }, 60);
  });
}
function deptOpps(root) {
  root = page(root, 'wd-opp');
  const T = T0(), E = exec(), S = W.oppStats(E.opps, T.day);
  root.appendChild(sec({ title: 'Pipeline', icon: 'bulb', right: wbtn('+ New', () => oppEdit(null), 'ghost sm') },
    h('div', { class: 'wc-metrics wd-met' }, h('div', {}, h('b', { class: 'tnum', text: String(S.open) }), h('span', { text: 'Open' })),
      h('div', {}, h('b', { class: 'tnum', text: money0(S.pipeline) }), h('span', { text: 'Total value' })),
      h('div', {}, h('b', { class: 'tnum', text: money0(S.weighted) }), h('span', { text: 'Weighted' }))),
    src(`Weighted = value × chance, open ones only${S.unvalued ? ` (${S.unvalued} without a value)` : ''}. Won this year: ${S.won} · ${money0(S.wonUsd)}. Entered by you.`)));
  root.appendChild(tabs([['open', 'Open', S.open], ['won', 'Won', S.byStage.find((x) => x.k === 'won').n], ['lost', 'Lost', S.byStage.find((x) => x.k === 'lost').n]], oppView, (k) => { oppView = k; A.render(); }, 'Opportunities'));
  const L = E.opps.filter((o) => (oppView === 'open' ? W.OPEN_STAGES.includes(o.stage) : o.stage === oppView)).sort(W.sortOpps);
  const p = sec({ title: oppView === 'open' ? 'Open opportunities' : oppView === 'won' ? 'Won' : 'Lost', icon: 'list', note: L.length ? String(L.length) : '' });
  if (!L.length) p.appendChild(empty(null, oppView === 'open' ? 'No open opportunities.' : `Nothing ${oppView} yet.`, oppView === 'open' ? ['Add an opportunity', () => oppEdit(null)] : null,
    oppView === 'open' ? 'A client, a deal, a partnership: its $ value, your chance, the stage and the next step.' : ''));
  else p.appendChild(h('ul', { class: 'wc-list' }, L.map((o) => { const late = o.due && o.due < T.day && W.OPEN_STAGES.includes(o.stage); return row([
    h('span', { class: 'wd-ar' }, t1(o.title, true), h('span', { class: 'r tnum', text: o.value != null ? money0(o.value) : '—' })),
    h('span', { class: 'wd-tm' }, chip((W.OPP_STAGES.find((s) => s[0] === o.stage) || [, ''])[1], o.stage === 'won' ? 'green' : o.stage === 'lost' ? 'line' : 'blue'), o.chance != null ? meta(o.chance + '% chance', 'tnum') : null, o.who ? meta(o.who) : null),
    o.next ? meta('Next: ' + o.next + (o.due ? ' · ' + (late ? 'was due ' : 'due ') + W.wmd(o.due) : ''), late ? 'late' : '') : null], null, '', () => oppEdit(o.id)); })));
  root.appendChild(p);
}

/* ------------------------------------------------------------------ Notes (the plan's notes list) */
let noteQ = '';
function noteEdit(id) {
  const n = id ? A.st.notes.find((x) => x.id === id) : null;
  sheet(n ? 'Note' : 'New note', (b) => {
    const t = h('input', { type: 'text', maxlength: '120', 'aria-label': 'Title', placeholder: 'Title', value: n ? n.title : '', style: 'font-size:17px;font-weight:600' });
    const x = h('textarea', { rows: '8', maxlength: '4000', 'aria-label': 'Note', placeholder: 'Write…', value: n ? n.text : '' });
    const tg = h('input', { type: 'text', maxlength: '120', 'aria-label': 'Tags', placeholder: '#mercury #idea', value: n ? n.tags.map((g) => '#' + g).join(' ') : '' });
    b.append(t, x, field('Tags', tg));
    b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Save', () => {
      const title = C.clip(t.value, 120), text = x.value.replace(/\r/g, '').slice(0, 4000);
      if (!title && !text.trim()) { t.focus(); toast('Write something first'); return; }
      const tags = C.normTask({ text: 'x', tags: tg.value.split(/[\s,]+/).filter(Boolean) }).tags, T = T0(), u = snap();
      if (n) Object.assign(n, { title, text, tags, at: T.ms }); else { if (A.st.notes.length >= C.MAX.notes) A.st.notes.shift(); A.st.notes.push({ id: C.newId('n'), title, text, tags, day: T.day, at: T.ms }); }
      closeAll(); commit('Note saved', u);
    }), n ? wbtn('Delete', () => { const u = snap(); A.st.notes = A.st.notes.filter((y) => y.id !== n.id); closeAll(); commit('Note deleted', u); }, 'danger') : null));
    setTimeout(() => { if (!n) t.focus(); }, 60);
  });
}
function deptNotes(root) {
  root = page(root, 'wd-notes');
  const N = A.st.notes.slice().sort((a, b) => (b.at || 0) - (a.at || 0) || (b.day || '').localeCompare(a.day || ''));
  const sq = h('input', { type: 'search', class: 'wd-search-in', placeholder: 'Search notes', 'aria-label': 'Search notes', value: noteQ, autocomplete: 'off' });
  root.appendChild(acts(h('label', { class: 'wd-search wd-grow' }, wico('search'), sq), wbtn('+ New', () => noteEdit(null))));
  const box = h('div'); root.appendChild(box);
  const draw = () => {
    clear(box); const k = noteQ.trim().toLowerCase();
    const L = k ? N.filter((n) => (n.title + ' ' + n.text + ' ' + n.tags.join(' ')).toLowerCase().includes(k.replace(/^#/, ''))) : N;
    const p = sec({ title: k ? 'Found' : 'Notes', icon: 'note', note: L.length ? String(L.length) : '' });
    if (!N.length) p.appendChild(empty(null, 'No notes yet.', ['Write a note', () => noteEdit(null)], 'Ideas, call notes, references. Tags with # make them easy to find.'));
    else if (!L.length) p.appendChild(empty(null, 'No note matches.'));
    else p.appendChild(h('ul', { class: 'wc-list' }, L.slice(0, 200).map((n) => row([t1(n.title || n.text.split('\n')[0].slice(0, 80) || 'Untitled', true),
      n.title && n.text ? meta(n.text.replace(/\s+/g, ' ').slice(0, 120)) : null,
      h('span', { class: 'wd-tm' }, n.tags.slice(0, 4).map((g) => chip('#' + g, 'line')), n.at ? meta(new Date(n.at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })) : n.day ? meta(W.md(n.day)) : null)], null, '', () => noteEdit(n.id)))));
    box.appendChild(p);
  };
  sq.addEventListener('input', () => { noteQ = sq.value; draw(); });
  draw();
}

/* ------------------------------------------------------------------ Analytics: computed only from his entries */
/** 8 weekly bars (his numbers only); a week reads '14' over 'Dec' under its bar. A series that is all zero says so in words instead. */
function bars(rows, key, fmt, tone, label, none) {
  if (!rows.some((r) => r[key])) return h('p', { class: 'wd-lead', text: none });
  const mx = Math.max(1, ...rows.map((r) => r[key] || 0));
  return h('div', { class: 'wd-chart', role: 'img', 'aria-label': label + ': ' + rows.map((r) => `${W.md(r.ws)} ${fmt(r[key] || 0)}`).join(', ') }, rows.map((r) => {
    const i = h('i', { class: tone || '' }); i.style.height = Math.round(((r[key] || 0) / mx) * 72) + 'px';
    const [mon, d] = W.md(r.ws).split(' ');
    return h('div', {}, h('b', { class: 'tnum', text: r[key] ? fmt(r[key]) : '' }), i, h('span', { class: 'wd-xl', 'aria-hidden': 'true' }, h('span', { text: d || '' }), h('span', { text: mon || '' })));
  }));
}
/** minutes for a narrow bar label: '45m', '1.5h' */
const hrs = (m) => (m < 60 ? `${Math.round(m)}m` : `${Math.round(m / 6) / 10}h`);
function deptAnalytics(root) {
  root = page(root, 'wd-ana');
  const T = T0(), Z = W.analytics(A.tasks, A.st, T.day, 8), cur = Z.rows[Z.rows.length - 1];
  root.appendChild(sec({ title: 'This week', icon: 'chart', note: 'from ' + W.md(cur.ws, T.day) },
    h('div', { class: 'wc-metrics wd-met4' },
      h('div', {}, h('b', { class: 'tnum', text: String(cur.done) }), h('span', { text: 'Tasks done' })),
      h('div', {}, h('b', { class: 'tnum', text: cur.onTimePct == null ? '—' : cur.onTimePct + '%' }), h('span', { text: 'On time' })),
      h('div', {}, h('b', { class: 'tnum', text: C.fmtDurS(cur.focusMin) }), h('span', { text: 'Focus' })),
      h('div', {}, h('b', { class: 'tnum', text: cur.habitPct == null ? '—' : cur.habitPct + '%' }), h('span', { text: 'Habits' })))));
  if (!Z.enough) {
    root.appendChild(sec({ title: 'Trends', icon: 'trend' }, empty(null, Z.activeWeeks ? 'One week of entries so far.' : 'Not enough entries yet.', ['Open Tasks', () => go('tasks')],
      'Trends show after two weeks with finished tasks, focus sessions or habit ticks. Nothing here is estimated: every number comes from what you enter.')));
  } else {
    root.appendChild(sec({ title: 'Tasks done per week', icon: 'checkbox', note: `avg ${Z.avgDone}` }, bars(Z.rows, 'done', String, '', 'Tasks done per week', 'No finished tasks in these 8 weeks yet.'),
      src(Z.onTimePct == null ? 'On-time share needs at least 3 finished tasks with a due date.' : `On time over 8 weeks: ${Z.onTimePct}% of ${Z.total.dated} finished tasks with a due date.`)));
    root.appendChild(sec({ title: 'Focus hours per week', icon: 'timer', note: `${Z.focusHours} h in 8 weeks` }, bars(Z.rows, 'focusMin', hrs, '', 'Focus per week', 'No full focus sessions in these 8 weeks yet.'),
      src('Only sessions that ran their full time or ended with the task done.')));
    if (Z.rows.some((r) => r.habitPct != null)) root.appendChild(sec({ title: 'Habit consistency', icon: 'leaf' }, bars(Z.rows.map((r) => ({ ...r, hp: r.habitPct || 0 })), 'hp', (v) => v + '%', 'grn', 'Habit consistency per week', 'No habit ticks in these 8 weeks yet.')));
  }
  const G = A.st.goals.filter((g) => !g.archived && !g.done && g.level !== 'vision');
  const ctx = { tasks: A.tasks, goals: A.st.goals, fin: A.fin, paid: A.paid, accts: { lit: A.M && A.M.lit, atlas: A.M && A.M.atlas } };
  const gp = sec({ title: 'Goal progress', icon: 'target', note: G.length ? String(G.length) : '' });
  if (!G.length) gp.appendChild(empty(null, 'No live goals.', ['Open Goals', () => go('goals')]));
  else gp.appendChild(h('ul', { class: 'wc-list' }, G.slice(0, 12).map((g) => { const p = C.goalProgress(g, ctx); return h('li', { class: 'wc-row' }, h('div', { class: 'main' },
    h('span', { class: 'wd-ar' }, t1(g.title), h('span', { class: 'r tnum', text: p.pct == null ? '—' : p.pct + '%' })), wbar(p.pct || 0, g.title))); })));
  root.appendChild(gp);
  root.appendChild(src(`Computed on this phone from your tasks, focus sessions, habits and goals${Z.since ? ` (first finished task ${W.md(Z.since, T.day)})` : ''}.`));
}

/* ------------------------------------------------------------------ Personal Development */
let devKind = '';
function devEdit(id) {
  const E = exec(), x = id ? E.dev.find((y) => y.id === id) : null, T = T0();
  sheet(x ? x.title : 'New item', (b) => {
    const t = h('input', { type: 'text', maxlength: '160', 'aria-label': 'Title', placeholder: 'e.g. Order flow reading, a course, a book', value: x ? x.title : '', style: 'font-size:17px' });
    const k = select(W.DEV_KINDS, x ? x.kind : devKind || 'skill', null, { 'aria-label': 'Kind' }), stt = select(W.DEV_STATUS, x ? x.status : 'active', null, { 'aria-label': 'Status' });
    const tot = h('input', { type: 'text', inputmode: 'decimal', maxlength: '10', 'aria-label': 'Total', placeholder: 'e.g. 320', value: x && x.total != null ? String(x.total) : '' });
    const un = h('input', { type: 'text', maxlength: '16', 'aria-label': 'Unit', placeholder: 'pages, lessons, hours', value: x ? x.unit : '' });
    const cu = h('input', { type: 'text', inputmode: 'decimal', maxlength: '10', 'aria-label': 'Done so far', value: x ? String(x.cur || 0) : '0' });
    const note = h('textarea', { rows: '3', maxlength: '1500', 'aria-label': 'Notes', placeholder: 'Key ideas, what to practise', value: x ? x.note : '' });
    b.append(t, h('div', { class: 'f2' }, field('Kind', k), field('Status', stt)), h('div', { class: 'f3' }, field('Done', cu), field('Total', tot), field('Unit', un)), field('Notes', note));
    if (x) {
      const amt = h('input', { type: 'text', inputmode: 'decimal', maxlength: '8', 'aria-label': 'Progress to add', placeholder: '+ ' + (x.unit || 'amount') });
      const ln = h('input', { type: 'text', maxlength: '120', 'aria-label': 'Log note', placeholder: 'What you did (optional)' });
      b.appendChild(h('div', { class: 'f' }, h('span', { text: 'Log progress' }), h('div', { class: 'addrow' }, amt, ln, wbtn('Log', () => { const a = Number(String(amt.value).replace(/[,+\s]/g, '')); if (!a) { amt.focus(); return; } const u = execSnap(); W.devLog(x, a, ln.value, T.day); execCommit('Progress logged', u); repaintSheet(); }, 'sm'))));
      if (x.log.length) b.appendChild(h('ul', { class: 'wc-list' }, x.log.slice(-8).reverse().map((l) => h('li', { class: 'wc-row' }, h('div', { class: 'main' }, h('span', { class: 't', text: `${l.amt > 0 ? '+' : ''}${l.amt} ${x.unit || ''}`.trim() }), l.note ? meta(l.note) : null), h('span', { class: 'r m', text: W.md(l.day, T.day) })))));
    }
    b.appendChild(h('div', { class: 'sh-foot' }, wbtn('Save', () => {
      const y = W.normDev({ ...(x || {}), id: x ? x.id : '', kind: k.value, title: t.value, unit: un.value, total: usdIn(tot.value), cur: usdIn(cu.value) || 0, status: stt.value, note: note.value,
        started: x ? x.started || T.day : T.day, finished: stt.value === 'done' ? (x && x.finished) || T.day : '', log: x ? x.log : [] });
      if (!y) { t.focus(); toast('Name it first'); return; }
      const u = execSnap();
      if (x) Object.assign(x, y); else { if (E.dev.length >= W.CAPS.dev) E.dev.shift(); E.dev.push(y); }
      closeAll(); execCommit('Saved', u);
    }), x ? wbtn('Delete', () => { const u = execSnap(); E.dev = E.dev.filter((z) => z.id !== x.id); closeAll(); execCommit('Deleted', u); }, 'danger') : null));
  });
}
function deptGrowth(root) {
  root = page(root, 'wd-dev');
  const E = exec(), T = T0();
  const n = (k) => E.dev.filter((x) => (!k || x.kind === k) && x.status !== 'done').length;
  root.appendChild(tabs([['', 'All', n('')], ...W.DEV_KINDS.map(([k, l]) => [k, l + 's', n(k)])], devKind, (k) => { devKind = k; A.render(); }, 'Kinds'));
  const L = E.dev.filter((x) => !devKind || x.kind === devKind), live = L.filter((x) => x.status !== 'done'), done = L.filter((x) => x.status === 'done');
  const item = (x) => { const p = W.devPct(x), last = x.log[x.log.length - 1]; return row([
    h('span', { class: 'wd-ar' }, t1(x.title, true), h('span', { class: 'r tnum', text: p == null ? '' : p + '%' })),
    p != null ? wbar(p, x.title, x.status === 'done' ? 'green' : '') : null,
    h('span', { class: 'wd-tm' }, chip((W.DEV_KINDS.find((k) => k[0] === x.kind) || [, ''])[1], 'line'), x.total ? meta(`${x.cur} of ${x.total} ${x.unit}`.trim(), 'tnum') : null,
      x.status === 'paused' ? chip('Paused', 'amber') : null, last ? meta('last ' + W.md(last.day, T.day)) : null)], null, '', () => devEdit(x.id)); };
  const p = sec({ title: 'In progress', icon: 'trend', note: live.length ? String(live.length) : '', right: wbtn('+ New', () => devEdit(null), 'ghost sm') });
  if (!live.length) p.appendChild(empty(null, devKind ? `No ${devKind}s in progress.` : 'Nothing in progress yet.', ['Add a skill, course or book', () => devEdit(null)], 'Set a total (pages, lessons, hours) to see progress; log what you did as you go.'));
  else p.appendChild(h('ul', { class: 'wc-list' }, live.map(item)));
  root.appendChild(p);
  if (done.length) root.appendChild(sec({ title: 'Finished', icon: 'checkcircle', note: String(done.length) }, h('ul', { class: 'wc-list' }, done.map(item))));
}

/* ------------------------------------------------------------------ Settings: day hours, week start, backup of EVERY planner key, data sources */
function plannerEntries() {
  const out = [];
  try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.startsWith(W.PLANNER_PREFIX)) out.push([k, localStorage.getItem(k)]); } } catch (e) { /* private mode */ }
  return out;
}
function writeEntries(keys) {
  let ok = true;
  for (const k of Object.keys(keys)) { try { localStorage.setItem(k, keys[k]); } catch (e) { ok = false; } }
  return ok;
}
function deptSettings(root) {
  root = page(root, 'wd-set');
  const T = T0(), P = A.st.prefs;
  const set = (patch, msg) => { Object.assign(P, patch, { daySet: true }); commit(msg || 'Saved'); };
  root.appendChild(sec({ title: 'Your day', icon: 'clock', right: P.daySet ? null : chip('defaults', 'amber') },
    h('div', { class: 'form' },
      h('div', { class: 'f2' }, field('Day starts', h('input', { type: 'time', value: P.wake, onchange: (e) => { if (C.hmOk(e.target.value) && e.target.value < P.sleep) set({ wake: e.target.value }); else toast('Start must be before the end'); } })),
        field('Day ends', h('input', { type: 'time', value: P.sleep, onchange: (e) => { if (C.hmOk(e.target.value) && e.target.value > P.wake) set({ sleep: e.target.value }); else toast('End must be after the start'); } }))),
      h('div', { class: 'wd-kv' }, h('span', { text: 'Week starts' }), h('b', { text: 'Monday' })),
      !P.daySet ? wbtn('These are right', () => set({}, 'Day saved'), 'soft') : null),
    src('The planner fills tasks only between these times, around your fixed commitments and events. Weeks run Monday to Sunday everywhere in the Planner.')));
  /* fixed commitments */
  const fx = sec({ title: 'Fixed commitments', icon: 'calendar', note: P.fixed.length ? String(P.fixed.length) : '' });
  if (P.fixed.length) fx.appendChild(h('ul', { class: 'wc-list' }, P.fixed.map((f) => h('li', { class: 'wc-row' }, h('div', { class: 'main' }, t1(f.label, true), meta(`${f.days.length === 7 ? 'Every day' : f.days.join() === '1,2,3,4,5' ? 'Weekdays' : f.days.map((d) => C.WD[d]).join(', ')} · ${C.fmtTime(f.start)}–${C.fmtTime(f.end)}`)),
    wbtn('Remove', () => { const u = snap(); P.fixed = P.fixed.filter((x) => x !== f); commit('Removed', u); }, 'ghost sm')))));
  else fx.appendChild(h('p', { class: 'wc-meta', text: 'Nothing entered. Add your job hours, the gym, anything the planner must never fill.' }));
  const lab = h('input', { type: 'text', maxlength: '60', placeholder: 'Work', 'aria-label': 'Commitment name' }), fs = h('input', { type: 'time', value: '09:00', 'aria-label': 'Starts' }), fe = h('input', { type: 'time', value: '17:00', 'aria-label': 'Ends' });
  const days = new Set([1, 2, 3, 4, 5]), dg = h('div', { class: 'days', role: 'group', 'aria-label': 'Days' });
  const paintDays = () => { clear(dg); [1, 2, 3, 4, 5, 6, 0].forEach((d) => dg.appendChild(h('button', { type: 'button', 'aria-pressed': String(days.has(d)), 'aria-label': C.WDL[d], onclick: () => { if (days.has(d)) days.delete(d); else days.add(d); paintDays(); } }, C.WD[d].slice(0, 2)))); };
  paintDays();
  fx.appendChild(h('details', { class: 'sub', open: !P.fixed.length }, h('summary', {}, 'Add a commitment'), h('div', { class: 'form' }, lab, dg, h('div', { class: 'f2' }, field('From', fs), field('To', fe)),
    wbtn('Add', () => { const f = C.normFixed({ label: lab.value || 'Work', days: [...days], start: fs.value, end: fe.value, kind: /sleep/i.test(lab.value) ? 'sleep' : /work|job|shift/i.test(lab.value) ? 'work' : 'other' }); if (!f) { toast('Pick days and two different times'); return; } P.fixed.push(f); set({}, 'Commitment added'); }))));
  root.appendChild(fx);
  /* alerts */
  if (typeof window !== 'undefined' && 'Notification' in window) root.appendChild(sec({ title: 'Alerts', icon: 'clock' },
    h('div', { class: 'wc-btns' }, wbtn(P.notify && Notification.permission === 'granted' ? 'Alerts on' : 'Allow alerts', async () => { try { const r = await Notification.requestPermission(); P.notify = r === 'granted'; commit(r === 'granted' ? 'Alerts on while the Planner is open' : 'Alerts not allowed'); } catch (e) { toast('Alerts are not available here'); } }, P.notify ? 'soft' : ''),
      P.notify ? wbtn('Turn off', () => { P.notify = false; commit('Alerts off'); }, 'ghost') : null),
    src('Event reminders and timed tasks alert you while the Planner is open. Nothing is sent from a server.')));
  /* backup: every planner key */
  const E = exec(), ent = plannerEntries();
  const msg = h('p', { class: 'wc-meta', 'aria-live': 'polite' });
  const doImport = (text) => {
    let x = null; try { x = JSON.parse(text); } catch (e) { msg.textContent = 'That is not a readable backup (not JSON). Nothing was changed.'; return; }
    const r = W.importAll(x); if (!r.ok) { msg.textContent = r.why + ' Nothing was changed.'; return; }
    const before = W.exportAll(plannerEntries(), Date.now());
    try { localStorage.setItem('ren.planner.backup', JSON.stringify(before)); } catch (e) { /* full: the import still runs, Undo below keeps it in memory */ }
    if (!writeEntries(r.keys)) { writeEntries(before.keys); msg.textContent = 'This phone could not store it (storage full or private mode). Nothing was changed.'; return; }
    load(); dropExecCache(); A.render();
    toast(`Imported ${r.n} planner key${r.n === 1 ? '' : 's'}${r.skipped ? ` (${r.skipped} skipped)` : ''}`, () => { for (const k of Object.keys(r.keys)) { try { if (!(k in before.keys)) localStorage.removeItem(k); } catch (e) { /* ok */ } } writeEntries(before.keys); load(); dropExecCache(); A.render(); toast('Import undone'); });
  };
  const fileIn = h('input', { type: 'file', accept: 'application/json,.json', 'aria-label': 'Import a backup file' }), ta = h('textarea', { rows: '3', placeholder: 'Or paste a backup here', 'aria-label': 'Paste a backup' });
  fileIn.addEventListener('change', () => { const f = fileIn.files && fileIn.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => doImport(String(rd.result || '')); rd.readAsText(f); });
  root.appendChild(sec({ title: 'Backup', icon: 'db', id: 'backup' },
    h('p', { class: 'wd-lead', text: `Saved on this phone only (this browser): ${A.tasks.length} tasks, ${A.st.events.length} events, ${A.st.goals.length} goals, ${A.st.projects.length} projects, ${A.st.habits.length} habits, ${A.st.reviews.length} reviews, ${A.st.notes.length} notes, ${E.decisions.length} logged decisions, ${E.opps.length} opportunities, ${E.dev.length} development items. No cloud sync: export a copy now and then.` }),
    h('div', { class: 'wc-btns' }, wbtn('Export everything', () => {
      const blob = new Blob([JSON.stringify(W.exportAll(plannerEntries(), Date.now()), null, 1)], { type: 'application/json' }), a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = `olympus-planner-all-${T.day}.json`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); toast('Backup downloaded');
    }, '', { 'data-act': 'export' })),
    h('details', { class: 'sub' }, h('summary', {}, 'Import a backup'), h('div', { class: 'form' }, fileIn, ta, wbtn('Import pasted text', () => doImport(ta.value), 'soft', { 'data-act': 'import' }), msg,
      src('Importing replaces the planner keys in the file; everything else stays. The current plan is saved aside first (ren.planner.backup) and Undo works right after. Older planner exports (tasks + plan) are read too.'))),
    src(`Keys in the export: ${ent.filter(([k, v]) => W.keyOk(k, v)).map(([k]) => k).join(', ') || 'none yet'}. Your Money entries (savings goals) have their own backup on the Money page.`)));
  /* data sources */
  const M = A.M, ec = econInfo(), R = repoDec();
  const srcRow = (name, state, text) => h('li', { class: 'wc-row' }, h('div', { class: 'main' }, t1(name, true), meta(text)), chip(state[0], state[1]));
  root.appendChild(sec({ title: 'Data sources', icon: 'link' }, h('ul', { class: 'wc-list' },
    srcRow('This phone', ['saved', 'green'], 'Tasks, plan, reviews, notes, decision log, opportunities, development (ren.planner.*). Never uploaded.'),
    srcRow('Live PC report', M ? ['live', 'green'] : ['waiting', 'amber'], M ? 'Account progress for the payout goals and Goals (simulated $).' : 'Not loaded yet: payout goals wait for it.'),
    srcRow('Economic calendar', ec.ok ? ['loaded', 'green'] : ['not loaded', 'amber'], ec.text),
    srcRow('Money truth', M && M.money && M.money.has ? ['loaded', 'green'] : ['not loaded', 'amber'], 'money/truth.json: real payouts, eval costs, net (read only).'),
    srcRow('Decide cards', R ? ['loaded', 'green'] : ['not loaded', 'amber'], `business/decisions.json${R && R.updated ? ', updated ' + W.md(R.updated, T.day) : ''} (read only).`),
    srcRow('Money entries', ['saved', 'green'], `ren.money.v1 on this phone: ${A.fin.length} savings goal${A.fin.length === 1 ? '' : 's'} (shared with the Money page).`))));
}

/* ------------------------------------------------------------------ the routes */
export const DEPTS = { calendar: deptCalendar, projects: deptProjects, focus: deptFocus, habits: deptHabits, finance: deptFinance, notes: deptNotes, decisions: deptDecisions,
  reviews: deptReviews, opportunities: deptOpps, analytics: deptAnalytics, growth: deptGrowth, settings: deptSettings };
export { exec, saveExec, setExec };
