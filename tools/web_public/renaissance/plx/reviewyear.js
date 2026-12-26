/* THE YEAR IN PIXELS (part of review.js): every day one square, months across (down the side on a wide screen). One canvas; a finger slides over it, the day it
 * is on is read out above it, the arrows step day by day. Four ways to look: tasks finished, focus minutes, habits, how he said the day was. */
import * as K from './reviewcore.js?v=1';
const { plural: pl } = K; let kind = 'done';

export function yearPage(el, api, box, arg) {
  const { h, clear, wcPanel, icon, wcChip, A } = api.ui, C = api.C, T = api.now(), y0 = Number(T.day.slice(0, 4)), y = /^\d{4}$/.test(arg || '') && Number(arg) <= y0 ? Number(arg) : y0, root = h('div', { class: 'rv-year' }); el.appendChild(root);
  let Y, sel = y === y0 ? T.day : `${y}-12-31`, G = null; const wide = matchMedia('(min-width: 900px)');
  const cv = h('canvas', { tabindex: '0', role: 'slider', 'aria-label': `The days of ${y}`, 'aria-valuemin': '1', 'aria-valuemax': '366' }), info = h('div', { class: 'rv-info', 'aria-live': 'polite' }), head = h('div'), p = wcPanel({ title: '', cls: 'rv-yp' }); p.querySelector('.wc-ph').remove(); p.setAttribute('aria-label', `The year ${y}`);
  const first = [A.tasks.reduce((m, t) => (t.done && t.doneAt ? Math.min(m, t.doneAt) : m), Infinity), A.st.focus.reduce((m, s) => Math.min(m, s.start), Infinity)].reduce((a, b) => Math.min(a, b)), oldest = Math.min(y0, Number.isFinite(first) ? new Date(first).getFullYear() : y0, ...Object.keys(A.st.habitLog).concat(Object.keys(box.get().days)).map((d) => Number(d.slice(0, 4))));
  const nav = (n, label, to, off) => h('button', { type: 'button', class: 'rv-nav', 'aria-label': label, disabled: off, onclick: () => api.go('x/review/year/' + to) }, icon(n));
  root.append(h('div', { class: 'rv-bar' }, nav('left', `The year ${y - 1}`, y - 1, y <= oldest), h('div', {}, h('b', { text: String(y) }), h('small', { text: 'The year in pixels' })), nav('right', `The year ${y + 1}`, y + 1, y >= y0)));
  const tabs = h('div', { class: 'wc-tabs rv-kinds', role: 'group', 'aria-label': 'What a square shows' }); root.append(tabs, p); p.append(head, info, h('div', { class: 'rv-cv' }, cv));   // the readout sits above the squares: a finger on them never covers it

  function paint() {
    const w = cv.parentElement.clientWidth; if (!w) return; const W = wide.matches, cols = W ? 31 : 12, rows = W ? 12 : 31, lx = W ? 40 : 26, ly = 22, gap = W ? 4 : 3, cw = (w - 2 - lx + gap) / cols, ch = W ? Math.min(34, cw) : Math.min(21, cw), H = Math.ceil(ly + rows * ch) + 1, dpr = Math.min(3, devicePixelRatio || 1), cs = getComputedStyle(cv), v = (n) => cs.getPropertyValue(n).trim();
    cv.width = Math.round(w * dpr); cv.height = Math.round(H * dpr); cv.style.height = H + 'px'; const g = cv.getContext('2d'); g.scale(dpr, dpr); g.font = `500 13px ${cs.fontFamily}`; g.textBaseline = 'middle';
    const ink = v('--wc-text2'), empty = v('--wc-track'), lv = [1, 2, 3, 4].map((n) => v('--rv-l' + n)), line = v('--wc-text'), rr = (x, yy, a, b, r) => { g.beginPath(); if (g.roundRect) g.roundRect(x, yy, a, b, r); else g.rect(x, yy, a, b); };
    G = { lx, ly, cw, ch, W };
    g.fillStyle = ink; g.textAlign = W ? 'left' : 'center'; for (let m = 0; m < 12; m++) { if (W) g.fillText(C.MON[m], 0, ly + m * ch + (ch - gap) / 2); else g.fillText(cw > 27.5 ? C.MON[m] : C.MON[m][0], lx + m * cw + (cw - gap) / 2, 8); }
    g.textAlign = W ? 'center' : 'left'; for (const d of [1, 5, 10, 15, 20, 25, 30]) { if (W) g.fillText(String(d), lx + (d - 1) * cw + (cw - gap) / 2, 8); else g.fillText(String(d), 0, ly + (d - 1) * ch + (ch - gap) / 2); }
    for (let m = 1; m <= 12; m++) for (let d = 1; d <= C.daysInMonth(y, m); d++) {
      const day = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`, x = lx + (W ? d - 1 : m - 1) * cw, yy = ly + (W ? m - 1 : d - 1) * ch, a = cw - gap, b = ch - gap, l = Y.level(day);
      if (day > T.day) { g.fillStyle = empty; g.beginPath(); g.arc(x + a / 2, yy + b / 2, 1.5, 0, 7); g.fill(); } else { g.fillStyle = l ? lv[l - 1] : empty; rr(x, yy, a, b, 4); g.fill(); }
      if (day === sel) { g.strokeStyle = line; g.lineWidth = 2; rr(x - 1, yy - 1, a + 2, b + 2, 5); g.stroke(); }
    }
  }
  function say() {
    const F = K.dayFacts(C, A.tasks, A.st, box.get(), sel), rows = [F.done.length ? `${pl(F.done.length, 'task')} finished: ${K.listWords(F.done.map((t) => t.text), 3)}` : '', F.focus ? `${C.fmtDur(F.focus)} of timed focus` : '', F.habits[1] && F.habits[0] ? `${F.habits[0]} of ${pl(F.habits[1], 'habit')}` : '', F.wins.length ? `Win: ${F.wins[0].text}` : '', F.said && (F.said.wins || F.said.well) ? `You wrote: ${F.said.wins || F.said.well}` : ''].filter(Boolean);
    const st = (n, l, by) => h('button', { type: 'button', class: 'rv-nav', 'aria-label': l, disabled: C.addDays(sel, by) > T.day || !C.addDays(sel, by).startsWith(y + '-'), onclick: () => move(by) }, icon(n));
    cv.setAttribute('aria-valuenow', String(C.daysBetween(`${y}-01-01`, sel) + 1)); cv.setAttribute('aria-valuetext', C.dayLong(sel) + (rows.length ? ': ' + rows.join('. ') : ': nothing written'));
    clear(info).append(h('div', { class: 'rv-bar in' }, st('left', 'The day before', -1), h('div', {}, h('b', { text: C.dayLong(sel) }), F.mark ? h('small', { text: K.MARKS[F.mark] }) : null), st('right', 'The day after', 1)), rows.length ? h('ul', {}, rows.map((r) => h('li', { text: r }))) : h('p', { class: 'rv-lead', text: 'Nothing written for this day.' }));
  }
  function move(by, to) { const d = to || C.addDays(sel, by); if (!d.startsWith(y + '-') || d > T.day || d === sel) return; sel = d; paint(); say(); }
  function draw() {
    Y = K.year(C, A.tasks, A.st, box.get(), String(y), kind, T.day); const unit = { done: (v) => `${v} finished`, focus: (v) => C.fmtDur(v), habits: (v) => `${v}% of your habits`, mark: (v) => K.MARKS[v] }[kind], passed = C.daysBetween(`${y}-01-01`, y === y0 ? T.day : `${y}-12-31`) + 1, since = Y.first ? C.daysBetween(Y.first, y === y0 ? T.day : `${y}-12-31`) + 1 : 0;
    const total = { done: `${Y.sum.toLocaleString('en-US')} ${Y.sum === 1 ? 'task' : 'tasks'} finished`, focus: `${C.fmtDur(Y.sum)} of focus`, habits: `${pl(Y.n, 'day')} with a habit done`, mark: `${pl(Y.n, 'evening')} closed` }[kind];
    clear(tabs).append(...K.YEAR_KINDS.map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(v === kind), onclick: () => { kind = v; draw(); } }, l)));
    clear(head).append(h('h2', { class: 'rv-h', text: Y.n ? total : 'Your year starts here' }), h('p', { class: 'rv-lead', text: Y.n ? `${Y.n} of the ${since} days since ${C.dayShort(Y.first)}${kind === 'mark' ? '' : `. Best: ${C.dayShort(Y.top)}, ${unit(Y.V[Y.top])}`}.` : { done: 'Each finished task colors its day.', focus: 'Each focus timer colors its day.', habits: 'Each habit you tick colors its day.', mark: 'Close a day in Tonight and say how it was. It becomes a square here.' }[kind] }),
      h('ul', { class: 'rv-leg yr' }, K.LEGEND[kind].map((l, i) => h('li', {}, h('i', { style: `background:var(--rv-l${i + 1})` }), l))));
    paint(); say();
  }
  const at = (e) => { if (!G) return null; const r = cv.getBoundingClientRect(), a = Math.floor((e.clientX - r.left - G.lx) / G.cw), b = Math.floor((e.clientY - r.top - G.ly) / G.ch), m = (G.W ? b : a) + 1, d = (G.W ? a : b) + 1; if (m < 1 || m > 12 || d < 1 || d > C.daysInMonth(y, m)) return null; return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`; };
  let down = false; const hit = (e) => { const d = at(e); if (d) move(0, d); };
  cv.addEventListener('pointerdown', (e) => { down = true; hit(e); }); cv.addEventListener('pointercancel', () => { down = false; }); cv.addEventListener('pointermove', (e) => { if (down) hit(e); }); addEventListener('pointerup', () => { down = false; }, { signal: api.signal });
  cv.addEventListener('keydown', (e) => { const W = G && G.W, k = { ArrowLeft: W ? -1 : -30, ArrowRight: W ? 1 : 30, ArrowUp: W ? -30 : -1, ArrowDown: W ? 30 : 1 }[e.key]; if (k) { e.preventDefault(); if (Math.abs(k) === 1) move(k); else { const t = C.addMonths(sel, k > 0 ? 1 : -1); move(0, t); } } });
  const ro = new ResizeObserver(() => paint()); ro.observe(cv.parentElement); api.signal.addEventListener('abort', () => ro.disconnect(), { once: true }); api.bus.on('theme', () => setTimeout(paint, 30));
  el.rvAgain = draw; draw();
}
