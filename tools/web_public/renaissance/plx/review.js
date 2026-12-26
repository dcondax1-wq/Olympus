/* THE REVIEW (wave 12-26, lane p-review): #x/review/tonight closes the day in two minutes, #x/review/week writes the week by itself,
 * #x/review/year is every day as one square. The card sits at the end of Today from 5 PM to 3 AM.
 * His words are saved in the planner's own reviews (kinds evening and weekly: More, Reviews shows the same entries); this part's store keeps only
 * the evenings he closed (how the day was, how long it took) and a half-finished one. Nothing is written before he taps. */
import * as K from './reviewcore.js?v=1';
import { weekPage } from './reviewweek.js?v=1';
import { yearPage } from './reviewyear.js?v=1';

const css = () => { if (typeof document === 'undefined' || document.querySelector('link[data-plx-review]')) return; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./review.css?v=1', import.meta.url).href; l.dataset.plxReview = ''; document.head.appendChild(l); };
const box = (api) => api.store('review', K.BLANK);
const V = { again: '', from: 0, undo: null, back: '' };               // only while the page is open
const { plural: pl } = K;

/* ------------------------------------------------------------------ the card on Today */
function cardDraw(el, api) {
  const { h, wcPanel, wcBtn, clear, ico, A } = api.ui, C = api.C, T = api.now(), D = K.closingDay(C, T), own = box(api).get(), was = K.shutOf(A.st, A.tasks, own, D.day), doneN = A.tasks.filter((t) => t.done && t.doneAt && C.dayOf(new Date(t.doneAt)) === D.day).length, L = K.loose(C, A.tasks, D.day);
  const wd = C.dow(D.day), ws = C.weekStart(D.day), weekEnd = wd === 0 || wd === 6 || wd === 5, wrote = A.st.reviews.some((r) => r.kind === 'weekly' && r.day === ws);
  const p = wcPanel({ icon: was ? 'checkcircle' : 'bed', title: was ? 'Day closed' : 'Close the day', side: was ? null : own.draft && own.draft.day === D.day ? 'half done' : 'about 2 minutes' });
  const first = was && (A.st.reviews.find((r) => r.kind === 'evening' && r.day === D.day) || { a: {} }).a.first;
  p.append(h('p', { class: 'rv-lead', text: was ? (first ? `First thing tomorrow: ${first}` : 'Nothing left to do tonight.') : `${doneN ? pl(doneN, 'task') + ' done' : 'Nothing ticked yet'}, ${L.all.length ? `${pl(L.all.length, 'loose end')} to settle` : 'no loose ends'}.` }),
    h('div', { class: 'wc-btns rv-btns' }, was ? wcBtn('See the day', () => api.go('x/review/tonight'), 'soft') : wcBtn(own.draft && own.draft.day === D.day ? 'Go on' : 'Start', () => api.go('x/review/tonight'), 'rv-go'),
      weekEnd ? wcBtn(wrote ? 'Your week' : 'Review the week', () => api.go('x/review/week'), 'soft') : wcBtn('Your week', () => api.go('x/review/week'), 'ghost')));
  clear(el).appendChild(p);
}

/* ------------------------------------------------------------------ the evening, three steps */
function tonight(el, api) {
  const { h, clear, wcPanel, wcBtn, wcChip, ico, A } = api.ui, ui = api.ui, C = api.C, B = box(api), root = h('div', { class: 'rv-night' }); el.appendChild(root);
  const D0 = K.closingDay(C, api.now()), half = B.get().draft, yd = C.addDays(D0.day, -1), old = halfDone(api, B.get(), yd);
  const D = old && V.back === yd ? { day: yd, next: D0.day, late: true } : D0, { day, next } = D;   // last evening, left half way, can still be finished
  V.from = Date.now(); let stop = false; api.signal.addEventListener('abort', () => { stop = true; }, { once: true });
  const blank = () => { const e = A.st.reviews.find((r) => r.kind === 'evening' && r.day === day), one = (v) => String(v || '').split('\n')[0], w = { good: e ? one(e.a.wins) : '', lesson: e ? one(e.a.lesson) : '' }; return { day, step: 0, i: 0, picks: {}, ...w, was: w, mark: 0, why: '', first: '', firstText: '' }; };
  let d = (() => { const o = B.get().draft; return o && o.day === day ? { ...blank(), ...o } : blank(); })();
  const keep = () => { B.set((s) => ({ ...s, draft: d })); };
  const words = (label, k, hint) => { const i = h('input', { type: 'text', value: d[k], maxlength: '300', placeholder: hint || '', autocomplete: 'off', enterkeyhint: 'done' }); i.addEventListener('input', () => { d[k] = i.value; keep(); }); return h('label', { class: 'rv-f' }, h('span', { text: label }), i); };
  const openT = () => K.loose(C, A.tasks, day), task = (id) => A.tasks.find((t) => t.id === id);
  const go = (n, back) => { d.step = n; if (n === 1) d.i = 0; keep(); draw(back ? 'back' : 'on'); scrollTo({ top: 0, behavior: 'auto' }); const t = root.querySelector('.rv-h'); if (t) t.focus({ preventScroll: true }); };
  const steps = () => { const names = D.late ? ['The day', 'Loose ends', 'Today'] : ['Today', 'Loose ends', 'Tomorrow']; return h('div', { class: 'rv-steps', role: 'group', 'aria-label': 'Three steps' }, names.map((n, i) => h('button', { type: 'button', class: i < d.step ? 'was' : '', 'aria-current': i === d.step ? 'step' : null, onclick: () => { if (i !== d.step) go(i, i < d.step); } }, h('i'), h('span', { text: n })))); };

  function first() {
    const F = K.dayFacts(C, A.tasks, A.st, B.get(), day), L = openT(), W = K.week(C, A.tasks, A.st, C.weekStart(day), day), today = W.days.find((x) => x.day === day), kept = today.items.filter((x) => x.s === 'kept' || x.s === 'late').length;
    const bits = [today.items.length ? `${kept} of ${today.items.length} planned` : '', today.extra.length ? `${today.extra.length} on top of the plan` : '', F.focus ? `${C.fmtDur(F.focus)} focus` : '', F.habits[1] ? `${F.habits[0]} of ${pl(F.habits[1], 'habit')}` : ''].filter(Boolean);
    const marks = h('div', { class: 'rv-marks', role: 'group', 'aria-label': 'How was the day?' }, [1, 2, 3, 4, 5].map((n) => h('button', { type: 'button', 'aria-pressed': String(d.mark === n), onclick: () => { d.mark = d.mark === n ? 0 : n; keep(); marks.querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', String(d.mark === i + 1))); } }, h('i', { class: 'l' + n }), h('span', { text: K.MARKS[n] }))));
    return [h('div', { class: 'rv-hero' }, h('h2', { class: 'rv-h', tabindex: '-1' }, h('b', { text: String(F.done.length) }), ` ${F.done.length === 1 ? 'task' : 'tasks'} done`), bits.length ? h('p', { class: 'rv-lead', text: bits.join(' · ') }) : null),
      F.done.length ? h('ul', { class: 'rv-done' }, F.done.slice(0, 5).map((t) => h('li', {}, ico('check', 'sm'), h('span', { text: t.text }))), F.done.length > 5 ? h('li', { class: 'more', text: `and ${F.done.length - 5} more` }) : null) : h('p', { class: 'rv-lead', text: L.all.length ? 'Nothing is ticked yet. The next step lets you tick what you did.' : 'Nothing was planned or ticked today. A rest day counts too.' }),
      h('h3', { class: 'rv-q', text: 'How was the day?' }), marks, words('One thing that went well', 'good', 'A few words are enough'),
      h('div', { class: 'rv-foot' }, wcBtn(L.all.length ? `Next: ${pl(L.all.length, 'loose end')}` : 'Next: tomorrow', () => go(L.all.length ? 1 : 2)))];
  }
  const PICK = [['done', 'I did it', 'check'], ['next', D.late ? 'Move to today' : 'Move to tomorrow', 'right'], ['later', 'Not now, keep for later', 'folder']], SAID = { done: 'Done', next: D.late ? 'Today' : 'Tomorrow', later: 'Later' };
  /* the card follows the finger: right = done, left = the next day; let go early and it goes back */
  function swipe(card, pick) {
    let x0 = null, y0 = 0, dx = 0, id = 0; const tag = h('span', { class: 'rv-tag', 'aria-hidden': 'true' }); card.append(tag);
    const end = (ok) => { if (x0 == null) return; x0 = null; api.drag(false); const k = dx > 90 ? 'done' : dx < -90 ? 'next' : ''; if (!ok || !k) { card.style.transform = ''; card.classList.remove('drag'); card.dataset.go = ''; return; } card.classList.remove('drag'); if (api.calm()) { pick(k); return; } card.style.transform = `translateX(${dx > 0 ? 110 : -110}%) rotate(${dx > 0 ? 4 : -4}deg)`; setTimeout(() => { if (!stop) pick(k); }, 150); };
    card.addEventListener('pointerdown', (e) => { if (!e.isPrimary || e.button) return; x0 = e.clientX; y0 = e.clientY; dx = 0; id = e.pointerId; });
    card.addEventListener('pointermove', (e) => { if (x0 == null || e.pointerId !== id) return; dx = e.clientX - x0; if (!card.classList.contains('drag')) { if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(e.clientY - y0)) return; card.classList.add('drag'); api.drag(true); try { card.setPointerCapture(id); } catch (x) { /* gone */ } } card.style.transform = `translateX(${dx}px) rotate(${dx / 60}deg)`; const g = dx > 90 ? 'done' : dx < -90 ? 'next' : ''; if (card.dataset.go !== g) { card.dataset.go = g; tag.textContent = g ? SAID[g] : ''; } });
    card.addEventListener('pointerup', () => end(true)); card.addEventListener('pointercancel', () => end(false)); return card;
  }
  function deck() {
    const L = openT(), all = L.all.slice(0, 60), left = all.filter((t) => !d.picks[t.id]), out = [];
    const cur = left[0], n = all.length - left.length;
    const pick = (id, k) => { d.picks[id] = k; keep(); if (navigator.vibrate) { try { navigator.vibrate(8); } catch (e) { /* no */ } } draw('card'); const b = root.querySelector('.rv-pick button, .rv-foot .wc-btn'); if (b) b.focus({ preventScroll: true }); };
    if (!all.length) out.push(h('h2', { class: 'rv-h', tabindex: '-1', text: 'No loose ends' }), h('p', { class: 'rv-lead', text: 'Everything for today is done or has its own day.' }));
    else if (cur) {
      const meta = [cur.due && cur.due < day ? `Late since ${C.dayShort(cur.due)}` : '', cur.est ? C.fmtDur(cur.est) : '', cur.dept ? ui.deptName(cur.dept) : '', K.timesMoved(cur) > 1 ? `moved ${K.timesMoved(cur)} times` : ''].filter(Boolean).join(' · ');
      out.push(h('div', { class: 'rv-count' }, h('h2', { class: 'rv-h sm', tabindex: '-1', text: `${n + 1} of ${all.length}` }), h('span', { class: 'rv-ticks', 'aria-hidden': 'true' }, all.length <= 20 ? all.map((t) => h('i', { class: d.picks[t.id] ? 'on' : t === cur ? 'now' : '' })) : null)),
        swipe(h('div', { class: 'rv-card' }, h('p', { class: 'rv-task', text: cur.text }), meta ? h('p', { class: 'rv-lead', text: meta }) : null), (k) => pick(cur.id, k)),
        h('div', { class: 'rv-pick' }, PICK.map(([k, label, ic], i) => h('button', { type: 'button', class: 'p-' + k, onclick: () => pick(cur.id, k) }, ico(ic), h('span', { text: label }), h('kbd', { 'aria-hidden': 'true', text: String(i + 1) })))),
        left.length > 1 ? h('div', { class: 'rv-foot' }, wcBtn(left.length > 12 ? `Keep all ${left.length} for later` : `All ${left.length} to ${D.late ? 'today' : 'tomorrow'}`, () => { for (const t of left) d.picks[t.id] = left.length > 12 ? 'later' : 'next'; keep(); draw('card'); }, 'soft'), wcBtn('Leave the rest', () => go(2), 'ghost')) : h('div', { class: 'rv-foot' }, wcBtn('Leave it as it is', () => go(2), 'ghost')));
    } else {
      out.push(h('h2', { class: 'rv-h', tabindex: '-1', text: 'All settled' }));
      if (all.some((t) => d.picks[t.id] !== 'done')) out.push(h('h3', { class: 'rv-q', text: 'Why did things move?' }), h('div', { class: 'rv-why', role: 'group', 'aria-label': 'Why did things move?' }, K.REASONS.map((r) => h('button', { type: 'button', 'aria-pressed': String(d.why === r), onclick: () => { d.why = d.why === r ? '' : r; keep(); draw(); } }, r))));
      out.push(h('div', { class: 'rv-foot' }, wcBtn('Next: tomorrow', () => go(2))));
    }
    const said = all.filter((t) => d.picks[t.id]); if (said.length) out.push(h('ul', { class: 'rv-said', 'aria-label': 'What you chose' }, said.slice().reverse().slice(0, 12).map((t) => h('li', {}, h('span', { text: t.text }), wcChip(SAID[d.picks[t.id]], d.picks[t.id] === 'done' ? 'green' : d.picks[t.id] === 'next' ? 'blue' : ''), h('button', { type: 'button', class: 'rv-x', 'aria-label': `Choose again: ${t.text}`, onclick: () => { delete d.picks[t.id]; keep(); draw(); } }, ico('back', 'sm'))))));
    if (L.all.length > 60) out.push(h('p', { class: 'rv-note', text: `${L.all.length - 60} older ones stay as they are for another evening.` }));
    return out;
  }
  function plan() {
    const M = K.tomorrow(C, A.tasks, A.st, next, d.picks, api.now()), out = [], sug = M.on.slice(0, 5), word = D.late ? 'today' : 'tomorrow';
    if (d.first && !M.on.some((t) => t.id === d.first)) d.first = '';
    out.push(h('div', { class: 'rv-hero' }, h('h2', { class: 'rv-h', tabindex: '-1', text: C.dayLong(next) }), h('p', { class: 'rv-lead', text: M.on.length ? `${pl(M.on.length, 'task')}, about ${C.fmtDur(M.need)}. ${M.free ? `${C.fmtDur(M.free)} free` : 'Nothing free'} between ${C.fmtTime(A.st.prefs.wake)} and ${C.fmtTime(A.st.prefs.sleep)}.` : 'Nothing is planned yet.' })));
    if (M.over) out.push(h('p', { class: 'rv-warn' }, ico('warn', 'sm'), h('span', { text: `That is ${C.fmtDur(M.over)} more than fits. Go one step back and keep something for later.` })));
    const N = K.pace(C, A.tasks, day); if (!M.over && N.enough && M.on.length > Math.max(N.mid + 1, N.mid * 1.5)) out.push(h('p', { class: 'rv-warn' }, ico('info', 'sm'), h('span', { text: `You usually finish ${N.mid} a day (last 4 weeks). ${M.on.length} is a lot: pick the first one well.` })));
    if (M.events.length) out.push(h('ul', { class: 'rv-ev' }, M.events.slice(0, 4).map((e) => h('li', {}, h('b', { text: C.fmtTime(e.start) }), h('span', { text: e.title })))));
    const rad = (id, text, meta) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(d.first === id && (id !== '' || !!d.firstText)), onclick: () => { d.first = d.first === id ? '' : id; if (d.first) d.firstText = ''; keep(); draw(); } }, h('i'), h('span', {}, h('b', { text }), meta ? h('small', { text: meta }) : null));
    out.push(h('h3', { class: 'rv-q', id: 'rvFirst', text: `The first thing ${word}` }), sug.length ? h('div', { class: 'rv-first', role: 'radiogroup', 'aria-labelledby': 'rvFirst' }, sug.map((t) => rad(t.id, t.text, [d.picks[t.id] === 'next' ? 'moved over' : '', t.est ? C.fmtDur(t.est) : '', t.time && t.due === next ? C.fmtTime(t.time) : '', t.prio === 1 ? 'highest priority' : ''].filter(Boolean).join(' · ')))) : null);
    const typed = words(sug.length ? 'Or something else' : 'Type it', 'firstText', 'One small, clear task'); typed.querySelector('input').addEventListener('input', (e) => { if (e.target.value.trim() && d.first) { d.first = ''; keep(); root.querySelectorAll('[role="radio"]').forEach((r) => r.setAttribute('aria-checked', 'false')); } }); out.push(typed);
    out.push(words('One lesson from today', 'lesson', 'If there is one'), h('div', { class: 'rv-foot' }, wcBtn('Close the day', shut, 'rv-shut', 'check')));
    return out;
  }
  function shut() {
    const own = B.get(), wasT = JSON.stringify(A.tasks), wasS = JSON.stringify(A.st), wasD = own.days[day], prev = K.shutOf(A.st, A.tasks, own, day), T = api.now(), secs = Math.round((Date.now() - V.from) / 1000);
    const r = K.close(C, A.tasks, A.st, { ...d, before: prev ? prev.moved + prev.later : 0 }, T), p = prev || { why: '', secs: 0, done: 0, moved: 0, later: 0 }, kept = d;   // a second time the same evening adds to the first
    const ended = { mark: d.mark, why: d.why && (r.moved || r.later) ? d.why : p.why, at: T.ms, tick: r.tick, secs: (secs < 3600 ? secs : 0) + p.secs, done: r.done + p.done, moved: r.moved + p.moved, later: r.later + p.later, trace: !!(r.done + r.moved + r.later) || A.st.reviews.some((x) => x.kind === 'evening' && x.day === day) };
    ui.save('Day closed'); B.set((s) => ({ ...s, draft: null, days: { ...s.days, [day]: ended } })); V.again = ''; const mine = A.st.updated;
    V.undo = () => { V.undo = null; if (A.st.updated !== mine) { api.toast('Something changed since. Use the Undo button of the planner'); return; } A.tasks = C.normTasks(JSON.parse(wasT)); A.st = C.normState(JSON.parse(wasS)); ui.save('Day open again'); B.set((s) => { const days = { ...s.days }; if (wasD) days[day] = wasD; else delete days[day]; return { ...s, days, draft: kept }; }); d = { ...kept }; A.render(); if (!stop) draw(); };
    A.render(); if (!stop) draw('closed'); scrollTo({ top: 0 });
  }
  function closed() {
    const own = B.get(), x = own.days[day], said = A.st.reviews.find((r) => r.kind === 'evening' && r.day === day), n = K.run(C, own, day), at = new Date(x.at), bits = [x.done ? `${x.done} ticked` : '', x.moved ? `${x.moved} moved to ${D.late ? 'today' : 'tomorrow'}` : '', x.later ? `${x.later} kept for later` : ''].filter(Boolean), ws = C.weekStart(day);
    const svg = (t, a, ...k) => { const e = document.createElementNS('http://www.w3.org/2000/svg', t); for (const q in a) e.setAttribute(q, a[q]); e.append(...k); return e; };
    const sky = svg('svg', { class: 'rv-sky', viewBox: '0 0 320 96', 'aria-hidden': 'true' }, svg('clipPath', { id: 'rvClip' }, svg('rect', { x: 0, y: 0, width: 320, height: 72 })), svg('g', { 'clip-path': 'url(#rvClip)' }, svg('circle', { class: 'halo', cx: 160, cy: 72, r: 46 }), svg('circle', { class: 'sun', cx: 160, cy: 72, r: 26 })), svg('path', { class: 'line', d: 'M8 72H312' }), svg('path', { class: 'ref', d: 'M138 79H182M146 85H174M153 91H167' }));
    const wk = h('div', { class: 'rv-seven', role: 'img', 'aria-label': `This week: ${pl([0, 1, 2, 3, 4, 5, 6].filter((i) => own.days[C.addDays(ws, i)]).length, 'evening')} closed` }, [0, 1, 2, 3, 4, 5, 6].map((i) => { const q = C.addDays(ws, i), o = own.days[q]; return h('span', { class: q === day ? 'td' : '' }, h('i', { class: o ? (o.mark ? 'l' + o.mark : 'cl') : '' }), h('small', { text: C.WD[C.dow(q)].slice(0, 2) })); }));
    return [h('div', { class: 'rv-end' }, sky, h('h2', { class: 'rv-h', tabindex: '-1', text: 'Day closed' }), h('p', { class: 'rv-lead', text: [C.fmtTime(`${String(at.getHours()).padStart(2, '0')}:${String(at.getMinutes()).padStart(2, '0')}`), x.secs ? (x.secs < 60 ? `${x.secs} seconds` : `${Math.floor(x.secs / 60)} min ${x.secs % 60} s`) : '', n > 1 ? `${n} evenings in a row` : ''].filter(Boolean).join(' · ') }), bits.length ? h('p', { class: 'rv-lead', text: bits.join(' · ') }) : null),
      said && said.a.first ? h('div', { class: 'rv-tom' }, h('small', { text: D.late ? 'First thing today' : 'First thing tomorrow' }), h('b', { text: said.a.first })) : null, wk,
      h('div', { class: 'rv-foot' }, wcBtn('Back to Today', () => api.go('daily')), wcBtn('Your week', () => api.go('x/review/week'), 'soft'), V.undo ? wcBtn('Undo', () => V.undo && V.undo(), 'ghost') : wcBtn('Change something', () => { d = { ...blank(), mark: x.mark }; const f = said && said.a.first && A.tasks.find((t) => !t.done && t.text === said.a.first && t.top === next); if (f) { d.first = f.id; d.hadFirst = true; } V.again = day; draw('back'); }, 'ghost'))];
  }
  function draw(how) {
    const y = root.offsetHeight, isClosed = K.shutOf(A.st, A.tasks, B.get(), day) && V.again !== day && !B.get().draft, p = wcPanel({ title: '', cls: 'rv-p' }); p.querySelector('.wc-ph').remove(); p.setAttribute('aria-label', 'Close the day');
    p.append(...(isClosed ? [h('div', { class: 'rv-body' }, closed())] : [steps(), h('div', { class: 'rv-body' }, [first, deck, plan][d.step]())])); clear(root).appendChild(p);
    if (old && D === D0 && !isClosed && d.step === 0) p.prepend(h('div', { class: 'rv-half' }, h('span', { text: `${C.WDL[C.dow(yd)]} evening is half done.` }), wcBtn('Finish it', () => { V.back = yd; stop = true; root.remove(); tonight(el, api); }, 'soft sm')));
    if (how && !api.calm()) p.querySelector('.rv-body').classList.add('in-' + how); if (how === 'closed') p.classList.add('set');
  }
  addEventListener('keydown', (e) => { if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || document.querySelector('dialog[open]')) return; const i = ['1', '2', '3'].indexOf(e.key), b = i >= 0 && root.querySelectorAll('.rv-pick button')[i]; if (b) { e.preventDefault(); b.click(); } }, { signal: api.signal });
  draw();
}

/* ------------------------------------------------------------------ the page */
/** last evening was started and never closed: the page opens on it, not on the week */
const halfDone = (api, own, yd) => { const x = own.draft, A = api.ui.A; return !!(x && x.day === yd && !K.shutOf(A.st, A.tasks, own, yd) && (x.good || x.lesson || x.mark || Object.keys(x.picks || {}).length)); };
export default {
  id: 'review', title: 'Review', line: 'Close the day, read your week, see your year', slots: ['today-end'], order: 80, hours: [17, 3],
  mount(el, api) { css(); el.classList.add('plx-review'); cardDraw(el, api); api.bus.on('minute', (t) => { if (t.min === 0) cardDraw(el, api); }); api.signal.addEventListener('abort', box(api).on(() => cardDraw(el, api)), { once: true }); },
  update(api) { cardDraw(api.el, api); },
  unmount() {},
  glance(api) {
    const C = api.C, D = K.closingDay(C, api.now()); if (K.shutOf(api.ui.A.st, api.ui.A.tasks, box(api).get(), D.day)) return 'Day closed';
    const n = K.loose(C, api.ui.A.tasks, D.day).all.length; return n ? `${pl(n, 'loose end')}, 2 min` : 'Close the day, 1 min';
  },
  page(el, api) {
    css(); el.classList.add('plx-review'); const { h } = api.ui, T = api.now(), [tab0, arg] = api.path.split('/'), own = box(api).get(), D = K.closingDay(api.C, T);
    const tab = ['tonight', 'week', 'year'].includes(tab0) ? tab0 : (T.min >= 1020 || T.min < K.NIGHT_END) && !K.shutOf(api.ui.A.st, api.ui.A.tasks, own, D.day) || halfDone(api, own, api.C.addDays(D.day, -1)) ? 'tonight' : 'week';
    el.appendChild(h('div', { class: 'wc-tabs rv-tabs', role: 'group', 'aria-label': 'Review' }, [['tonight', 'Tonight'], ['week', 'Week'], ['year', 'Year']].map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(v === tab), onclick: () => { if (v !== tab) api.go('x/review/' + v); } }, l))));
    if (tab === 'tonight') tonight(el, api); else if (tab === 'week') weekPage(el, api, box(api), arg); else yearPage(el, api, box(api), arg);
    /* the planner's own Undo, or another tab, changed the entries: read them again */
    let seen = api.ui.A.st.updated, st = api.ui.A.st; api.every(1000, () => { const A = api.ui.A; if (A.st.updated === seen && A.st === st) return; seen = A.st.updated; st = A.st; const f = document.activeElement; if (el.contains(f) && /INPUT|TEXTAREA/.test(f.tagName)) return; if (typeof el.rvAgain === 'function') el.rvAgain(); });
  },
  closePage(api) { V.again = ''; V.undo = null; V.back = ''; if (api && api.el) api.el.rvAgain = null; },
};
