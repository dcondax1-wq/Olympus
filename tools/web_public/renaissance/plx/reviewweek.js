/* THE WEEK (part of review.js): what was planned against what was done, where the time went, the hours that work, the wins, and the review itself,
 * written from his own entries and saved into the planner's own weekly reviews (kind weekly, day = the Monday). */
import * as K from './reviewcore.js?v=1';
const { plural: pl } = K, KEEP = {};                          // texts he is changing, by week, while the planner is open
const WORDS = { kept: 'done in time', late: 'done later', moved: 'moved on', open: 'still open', ahead: 'still to come', extra: 'not planned, done' };

/** Monday to Wednesday the week before is the one to look at, until its review is saved */
export function defaultWeek(C, st, day) { const ws = C.weekStart(day), w = C.dow(day), b = C.addDays(ws, -7); return w >= 1 && w <= 3 && !st.reviews.some((r) => r.kind === 'weekly' && r.day === b) ? b : ws; }

export function weekPage(el, api, box, arg) {
  const { h, clear, wcPanel, wcBtn, wcChip, ico, icon, A } = api.ui, ui = api.ui, C = api.C, T = api.now(), today = K.closingDay(C, T).day, nowMin = T.day === today ? T.min : 1440, thisWs = C.weekStart(today);
  const some = A.tasks.some((t) => t.done) || A.st.focus.length || A.st.reviews.length, ws = C.validDay(arg) && C.weekStart(arg) <= thisWs ? C.weekStart(arg) : some ? defaultWeek(C, A.st, today) : thisWs, root = h('div', { class: 'rv-week' }); el.appendChild(root);
  let sel = '', edit = false, hrs = null;
  const ctx = () => ({ tasks: A.tasks, goals: A.st.goals, fin: A.fin, paid: A.paid, accts: { lit: A.M && A.M.lit, atlas: A.M && A.M.atlas } });
  const go = (w) => api.go('x/review/week/' + w);

  function hero(W, TR) {
    const last = TR[TR.length - 2], most = Math.max(4, ...W.days.map((x) => x.items.length + x.extra.length)), H = 132, u = Math.min(22, Math.floor(H / most)), many = u < 6, tall = W.due + W.ahead + W.n.extra ? Math.max(64, (many ? H : most * u) + 6) : 20;
    const col = (x) => {
      const all = x.items.map((i) => i.s).concat(x.extra.map(() => 'extra')), c = {}; for (const s of all) c[s] = (c[s] || 0) + 1; const words = Object.keys(c).map((s) => `${c[s]} ${WORDS[s]}`).join(', ') || 'nothing planned';
      const parts = many ? Object.keys(c).map((s) => h('i', { class: 's-' + s, style: `height:${Math.max(3, Math.round((c[s] / most) * H))}px` })) : all.map((s) => h('i', { class: 's-' + s, style: `height:${u - (u > 10 ? 3 : 2)}px` }));
      return h('button', { type: 'button', class: (x.day === today ? 'td' : '') + (x.future ? ' fu' : ''), 'aria-pressed': String(sel === x.day), 'aria-label': `${C.dayLong(x.day)}: ${words}`, onclick: () => { sel = sel === x.day ? '' : x.day; draw(); } }, h('span', { class: 'st', style: `height:${tall}px` }, parts), h('small', { text: C.WD[C.dow(x.day)] }), h('small', { class: 'n', text: String(Number(x.day.slice(8))) }));
    };
    const title = W.due ? [h('b', { text: String(W.done) }), ` of ${W.due} planned ${W.due === 1 ? 'thing' : 'things'} done`] : W.finished.length ? [h('b', { text: String(W.finished.length) }), ` ${W.finished.length === 1 ? 'task' : 'tasks'} done`] : ['A quiet week so far'];
    const sub = W.due ? [`${W.pct}%${W.we >= today && W.ahead ? ' so far' : ''}`, last && last.due >= 5 && W.due >= 5 ? (last.pct === W.pct ? 'the same as the week before' : `${last.pct}% the week before`) : '', W.n.extra ? `${W.n.extra} more that ${W.n.extra === 1 ? 'was' : 'were'} not planned` : ''].filter(Boolean).join(' · ') : W.finished.length ? 'Give tasks a day and this shows how much of the plan came true.' : 'Plan a few tasks for a day and tick them. The rest of this page fills by itself.';
    const p = wcPanel({ title: '', cls: 'rv-hero2' }); p.querySelector('.wc-ph').remove(); p.setAttribute('aria-label', 'Planned against done');
    p.append(h('h2', { class: 'rv-h' }, title), h('p', { class: 'rv-lead', text: sub }), h('div', { class: 'rv-cols' + (many ? ' many' : ''), role: 'group', 'aria-label': 'The seven days. Tap one to read it' }, W.days.map(col)));
    const L = ['kept', 'late', 'moved', 'open', 'ahead', 'extra'].filter((k) => W.n[k]); if (L.length) p.append(h('ul', { class: 'rv-leg' }, L.map((k) => h('li', {}, h('i', { class: 's-' + k }), `${W.n[k]} ${WORDS[k]}`))));
    const WD = ws === thisWs && K.weekdays(C, A.tasks, A.st, ws, today); if (WD) p.append(h('p', { class: 'rv-note', text: `Your plan holds best on ${C.WDL[WD.best.d]}s (${WD.best.done} of ${WD.best.due} done in time) and least on ${C.WDL[WD.worst.d]}s (${WD.worst.done} of ${WD.worst.due}), last 8 weeks.` }));
    if (sel) { const x = W.days.find((q) => q.day === sel); p.append(h('div', { class: 'rv-day' }, h('h3', { text: C.dayLong(sel) }), x.items.length + x.extra.length ? h('ul', {}, x.items.map((i) => ({ ...i })).concat(x.extra.map((i) => ({ ...i, s: 'extra' }))).slice(0, 12).map((i) => h('li', {}, h('i', { class: 's-' + i.s }), h('span', { text: i.text }), h('small', { text: WORDS[i.s] + (i.moves > 1 ? `, moved ${i.moves} times` : '') })))) : h('p', { class: 'rv-lead', text: x.future ? 'Nothing planned yet.' : 'Nothing was planned.' }), x.items.length + x.extra.length > 12 ? h('p', { class: 'rv-note', text: `and ${x.items.length + x.extra.length - 12} more` }) : null)); }
    const R = TR.filter((x) => x.due >= 3); if (R.length >= 3) p.append(h('div', { class: 'rv-trend', role: 'img', 'aria-label': 'Share of the plan done, week by week: ' + R.map((x) => `${C.dayShort(x.ws)} ${x.pct}%`).join(', ') }, TR.map((x) => h('span', { class: x.ws === ws ? 'td' : '' }, h('small', { class: 'v', text: x.due >= 3 ? `${x.pct}%` : '' }), h('i', { style: `height:${x.due >= 3 ? Math.max(2, Math.round(x.pct * 0.4)) : 2}px` }), h('small', { text: `${Number(x.ws.slice(5, 7))}/${Number(x.ws.slice(8))}` })))), h('p', { class: 'rv-note', text: 'Share of the plan done, last 8 weeks. Weeks with fewer than 3 planned things stay empty.' }));
    return p;
  }
  function text(W, TR) {
    const ex = A.st.reviews.find((r) => r.kind === 'weekly' && r.day === ws), D = K.draft(C, A.tasks, A.st, box.get(), W, TR, ctx(), today, nowMin), nx = C.addDays(ws, 7), k = (KEEP[ws] ||= { a: null, next: null });
    const a = k.a || (ex ? { ...ex.a } : D), lines = (s) => { const x = String(s || '').split('\n').map((v) => v.trim()).filter(Boolean).slice(0, 3); while (x.length < 3) x.push(''); return x; }, plan = C.weekPlan(A.st, nx).priorities.map((p) => p.text), next = k.next || (ex && ex.a.next ? lines(ex.a.next) : plan.some(Boolean) ? plan.slice() : lines(D.next));
    const Q = [['done', 'What moved this week', 'Nothing finished yet. Tick a task and this writes itself.'], ['loops', 'Loose ends', 'No loose ends.'], ['goals', 'Goals', 'No goal with a measure yet.']], has = Q.some(([q]) => a[q]);
    const p = wcPanel({ icon: 'pen', title: ex ? 'Your review' : 'Your review, written for you', side: ex ? wcChip('Saved', 'green') : null, cls: 'rv-text' }), ideas = K.nextIdeas(C, A.tasks, A.st, W, today);
    if (!has && !edit) p.append(h('p', { class: 'rv-lead', text: 'Nothing to write yet. Finish a task or two and the words come from your own entries.' }));
    else for (const [q, label, none] of Q) {
      if (!edit) { p.append(h('h3', { class: 'rv-q', text: label }), a[q] ? h('div', { class: 'rv-say' }, String(a[q]).split('\n').map((l) => h('p', { text: l }))) : h('p', { class: 'rv-lead', text: none })); continue; }
      const t = h('textarea', { rows: '3', maxlength: '1500', value: a[q] || '' }), fit = () => { t.style.height = 'auto'; t.style.height = Math.min(320, t.scrollHeight + 2) + 'px'; }; t.addEventListener('input', () => { k.a = { ...(k.a || a), [q]: t.value }; fit(); }); setTimeout(fit, 0); p.append(h('label', { class: 'rv-f' }, h('span', { text: label }), t));
    }
    const inputs = [0, 1, 2].map((i) => { const x = h('input', { type: 'text', maxlength: '140', value: next[i], 'aria-label': `Next week, outcome ${i + 1}`, placeholder: ['The one that matters most', 'Second', 'Third'][i], autocomplete: 'off' }); x.addEventListener('input', () => { const n = (k.next || next).slice(); n[i] = x.value; k.next = n; chips(); }); return x; });
    const row = h('div', { class: 'rv-ideas' }), chips = () => { const n = k.next || next, L = ideas.filter((x) => !n.some((v) => v.trim().toLowerCase() === x.text.toLowerCase())), at = n.findIndex((v) => !v.trim()); clear(row); if (at < 0) return; row.append(...L.slice(0, 4).map((x) => h('button', { type: 'button', onclick: () => { const m = (k.next || next).slice(), i = m.findIndex((v) => !v.trim()); if (i < 0) return; m[i] = x.text; k.next = m; inputs[i].value = x.text; chips(); } }, icon('plus'), h('span', {}, h('b', { text: x.text }), h('small', { text: x.why }))))); };
    p.append(h('h3', { class: 'rv-q', text: 'Next week: three outcomes' }), h('ol', { class: 'rv-three' }, inputs.map((x) => h('li', {}, x))), row); chips();
    const save = () => {
      const full3 = ex && ex.a.next ? String(ex.a.next).split('\n').map((v) => v.trim()).filter(Boolean) : [], n = (k.next || next).map((v) => C.clip(v, 140)).filter(Boolean), b = {}, src = k.a || a; for (const q of ['done', 'loops', 'goals']) if (String(src[q] || '').trim()) b[q] = String(src[q]).trim().slice(0, 1500); const nx3 = (k.next || next).map((v) => v.trim()).filter(Boolean).concat(full3.slice(3)); if (nx3.length) b.next = nx3.join('\n').slice(0, 1500);   // lines past the third stay as he wrote them
      if (!Object.keys(b).length) { api.toast('Write at least one line first'); return; }
      const undo = ui.snap(), was = ex && ex.a.next ? lines(ex.a.next).filter(Boolean).map((v) => C.clip(v, 140)) : [], T2 = api.now(); if (ex) { ex.a = b; ex.at = T2.ms; } else A.st.reviews.push({ id: C.newId('r'), kind: 'weekly', day: ws, a: b, at: T2.ms });
      /* the three outcomes become next week's priorities; a line he wrote on the Week page himself is never replaced */
      let full = 0; if (n.length) { const wk = C.weekRef(A.st, nx), P = wk.priorities; for (const v of was) { const i = P.findIndex((x) => x.text === v && !x.done); if (i >= 0 && !n.includes(v)) P[i] = { text: '', done: false }; } for (const v of n) { if (P.some((x) => x.text === v)) continue; const i = P.findIndex((x) => !x.text); if (i < 0) { full++; continue; } P[i] = { text: v, done: false }; } wk.at = T2.ms; }
      const back = { ...k }; delete KEEP[ws]; edit = false; ui.commit(full ? `Review saved. ${pl(full, 'line')} did not fit into next week's three priorities` : n.length ? 'Review saved, next week has its priorities' : 'Review saved', () => { KEEP[ws] = back; undo(); }); draw();
    };
    const plain = () => [`Week of ${C.weekLabel(ws)}`, ...Q.filter(([q]) => (k.a || a)[q]).map(([q, l]) => `${l}\n${(k.a || a)[q]}`), (k.next || next).some((v) => v.trim()) ? `Next week\n${(k.next || next).filter((v) => v.trim()).map((v, i) => `${i + 1}. ${v}`).join('\n')}` : ''].filter(Boolean).join('\n\n');
    p.append(h('div', { class: 'rv-foot' }, wcBtn(ex ? 'Save the changes' : 'Save this review', save, ex && !k.a && !k.next ? 'soft' : ''), wcBtn(edit ? 'Read it' : 'Change the words', () => { edit = !edit; draw(); if (edit) { const t = root.querySelector('.rv-text textarea'); if (t) t.focus({ preventScroll: true }); } }, 'soft'),
      has ? wcBtn('Copy', () => { const ok = () => api.toast('Copied'), no = () => api.toast('This phone did not let me copy'); try { navigator.clipboard.writeText(plain()).then(ok, no); } catch (e) { no(); } }, 'ghost') : null,
      ex ? wcBtn('Write it again', () => { k.a = { ...D }; draw(); api.toast('Written again from your entries. Save to keep it'); }, 'ghost') : null));
    return p;
  }
  function winsP(W, TR) {
    const w = K.wins(C, A.tasks, A.st, W, TR, today), p = wcPanel({ icon: 'trophy', title: 'Wins', side: w.kept.length ? pl(w.kept.length, 'win') : null });
    const put = (x) => { const undo = ui.snap(), d = W.we < today ? W.we : today, win = C.normWin({ day: d, text: x.text, kind: x.kind, source: 'review' }); if (!win) return; A.st.wins.push(win); ui.commit('Kept as a win', undo); draw(); };
    if (w.kept.length) p.append(h('ul', { class: 'rv-wins' }, w.kept.slice(-8).map((x) => h('li', {}, ico('check', 'sm'), h('span', { text: x.text })))));
    if (w.ideas.length) p.append(w.kept.length ? h('h3', { class: 'rv-q', text: 'Worth keeping too' }) : h('p', { class: 'rv-lead', text: 'From what you finished. Keep the ones you are proud of.' }), h('ul', { class: 'rv-idea' }, w.ideas.map((x) => h('li', {}, h('span', {}, h('b', { text: x.text }), h('small', { text: x.why })), wcBtn('Keep', () => put(x), 'soft sm', null, { 'aria-label': `Keep as a win: ${x.text}` })))));
    if (!w.kept.length && !w.ideas.length) p.append(h('p', { class: 'rv-lead', text: 'Finish something marked highest priority, or a task that belongs to a goal, and it shows up here.' }));
    return p;
  }
  function area(W) {
    const R = K.byArea(C, A.tasks, A.st, W.ws, W.we, today, nowMin), p = wcPanel({ icon: 'clock', title: 'Where the time went' }), top = R.rows[0] ? R.rows[0].sum : 1, S = [['focus', 'timed focus'], ['cal', 'on your calendar'], ['set', 'length you set on finished tasks']];
    if (!R.sum) { p.append(h('p', { class: 'rv-lead', text: 'Nothing with a length yet. Start a focus timer, or give tasks a length.' })); return p; }
    p.append(h('p', { class: 'rv-lead', text: `About ${C.fmtDur(Math.round(R.sum / 15) * 15)} in all. Lengths you set are your own guess, the rest is timed or on your calendar.` }), h('ul', { class: 'rv-area' }, R.rows.map((x) => h('li', { 'aria-label': `${x.name}: ${C.fmtDur(x.sum)}` }, h('span', { text: x.name }), h('b', { text: C.fmtDurS(x.sum) }), h('div', { 'aria-hidden': 'true' }, S.map(([k]) => (x[k] ? h('i', { class: 'a-' + k, style: `width:${(x[k] / top) * 100}%` }) : null)))))),
      h('ul', { class: 'rv-leg' }, S.filter(([k]) => R[k]).map(([k, l]) => h('li', {}, h('i', { class: 'a-' + k }), `${C.fmtDurS(R[k])} ${l}`))));
    const G = K.guess(A.tasks, A.st); if (G.enough) p.append(h('p', { class: 'rv-note', text: G.ratio > 1.15 ? `Things take you ${G.ratio.toFixed(1)} times as long as you plan (${G.n} finished tasks with a real time).` : G.ratio < 0.85 ? `You finish faster than you plan: ${Math.round(G.ratio * 100)}% of the length you set (${G.n} finished tasks with a real time).` : `Your guesses are good: things take about as long as you plan (${G.n} finished tasks with a real time).` }));
    return p;
  }
  function hoursP() {
    const X = hrs = hrs || K.hours(C, A.tasks, A.st, box.get(), today), p = wcPanel({ icon: 'bolt', title: 'Your best hours' });
    if (!X.enough) { p.append(h('p', { class: 'rv-lead', text: `Too early to say: ${X.n} finished ${X.n === 1 ? 'thing' : 'things'} on ${pl(X.days, 'day')} in the last 8 weeks. It takes ${X.need} on at least ${K.HOURS_DAYS} days.` }), h('div', { class: 'wc-bar rv-early', role: 'progressbar', 'aria-label': 'History collected', 'aria-valuemin': '0', 'aria-valuemax': String(X.need), 'aria-valuenow': String(Math.min(X.n, X.need)) }, h('i', { style: `width:${Math.min(100, (Math.min(X.n / X.need, X.days / K.HOURS_DAYS)) * 100)}%` }))); return p; }
    const lo = Math.min(6, X.bins.findIndex((v) => v)), hi = Math.max(22, 23 - X.bins.slice().reverse().findIndex((v) => v)), m = Math.max(...X.bins), B = X.best, on = (i) => X.clear && i >= B.from && i < B.to;
    p.append(...[h('p', { class: 'rv-big', text: X.clear ? `${K.hourWord(B.from)} to ${K.hourWord(B.to)}` : 'No clear best hours yet' }), h('p', { class: 'rv-lead', text: X.clear ? `${B.n} of the ${X.n} things you finished in the last 8 weeks fell in these two hours: ${B.pct}%. Spread evenly over your day it would be ${B.even}%.` : `Your strongest two hours, ${K.hourWord(B.from)} to ${K.hourWord(B.to)}, hold ${B.n} of ${X.n}. Luck alone does that often, so do not plan around it yet.` }),
      h('div', { class: 'rv-hours', role: 'img', 'aria-label': 'Finished by hour: ' + X.bins.map((v, i) => (v ? `${K.hourWord(i)} ${v}` : '')).filter(Boolean).join(', ') }, Array.from({ length: hi - lo + 1 }, (_, k) => k + lo).map((i) => h('span', { class: on(i) ? 'on' : '' }, h('i', { style: `height:${X.bins[i] ? Math.max(4, Math.round((X.bins[i] / m) * 72)) : 2}px` }), i % 6 === 0 ? h('small', { text: K.hourWord(i) }) : null))),
      X.clear ? h('p', { class: 'rv-note', text: 'Put the hardest task there.' }) : null, X.batch ? h('p', { class: 'rv-note', text: `${X.batch} ticked in one go are left out: the hour says nothing about the work.` }) : null].filter(Boolean));
    return p;
  }
  function eves(W) {
    const E = K.evenings(C, A.st, W.ws, W.we), R = K.reasons(C, box.get(), C.addDays(W.we, -27), W.we), own = box.get(); if (!E.length && !R.length) return null;
    const p = wcPanel({ icon: 'note', title: 'From your evenings' }); if (E.length) p.append(h('dl', { class: 'rv-eve' }, E.map((x) => [h('dt', {}, C.dayShort(x.day), (own.days[x.day] || {}).mark ? wcChip(K.MARKS[own.days[x.day].mark]) : null), h('dd', {}, x.good ? h('p', { text: x.good }) : null, x.lesson ? h('p', { class: 'ls', text: 'Lesson: ' + x.lesson }) : null)])));
    if (R.length) p.append(h('p', { class: 'rv-note', text: `Why things moved, last 4 weeks: ${R.map((x) => `${x.text.toLowerCase()} ${x.n} ${x.n === 1 ? 'time' : 'times'}`).join(', ')}.` })); return p;
  }
  function draw() {
    const W = K.week(C, A.tasks, A.st, ws, today), TR = K.trend(C, A.tasks, A.st, ws, today), nav = (name, label, to, off) => h('button', { type: 'button', class: 'rv-nav', 'aria-label': label, disabled: off, onclick: () => go(to) }, icon(name));
    clear(root).append(h('div', { class: 'rv-bar' }, nav('left', 'The week before', C.addDays(ws, -7)), h('div', {}, h('b', { text: C.weekLabel(ws) }), h('small', { text: ws === thisWs ? 'This week' : ws === C.addDays(thisWs, -7) ? 'Last week' : pl(C.daysBetween(ws, thisWs) / 7, 'week') + ' ago' })), nav('right', 'The week after', C.addDays(ws, 7), ws >= thisWs)),
      h('div', { class: 'rv-grid' }, h('div', {}, hero(W, TR), text(W, TR)), h('div', {}, winsP(W, TR), area(W), hoursP(), eves(W))));
  }
  el.rvAgain = () => { hrs = null; draw(); }; draw();
}
