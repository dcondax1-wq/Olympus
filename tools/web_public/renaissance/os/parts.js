// Pieces the desk and the agent rooms share: an agent's mark, a line, a mission, a question that waits for his yes.
const el = (...a) => window.OS.el(...a);
const MARK = { jarvis: '<circle cx="12" cy="12" r="3.200" fill="currentColor"/><g class="o"><circle cx="12" cy="12" r="6.600" stroke-dasharray="7 3.360"/><circle cx="12" cy="12" r="10.200" stroke-dasharray="26 6" opacity=".6"/></g>',
  friday: '<path d="M7 14.500 10.500 11l2.500 2 4-4.500"/><g class="o"><circle cx="12" cy="12" r="10" stroke-dasharray="1.600 3.634" stroke-width="2.200"/></g>',
  edith: '<circle cx="12" cy="12" r="4"/><g class="o"><path d="M12 2a10 10 0 0 1 8.660 5M20.660 17A10 10 0 0 1 12 22M3.340 17a10 10 0 0 1 0-10"/></g>' };
export const gem = (id) => `<span class="gem" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.600" stroke-linecap="round">${MARK[id]}</svg></span>`;
export const button = (text, go, cls = '') => { const b = el('button', 'btn ' + cls, text); b.type = 'button'; b.onclick = async () => { b.disabled = true; await go(); b.disabled = false; }; return b; };
export function line(text, small, ...acts) { const r = el('div', 'row'); r.append(el('p', '', text)); if (small) r.append(el('small', '', small)); if (acts.length) { const a = el('div', 'acts'); a.append(...acts); r.append(a); } return r; }
export function wait(a, done) { const yes = async (y) => { await window.OS.post('approve', { id: a.id, yes: y }); done(); }, what = Object.entries(a.args || {}).map(([k, v]) => `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`).join(', '); return line(a.say, `${a.agent.toUpperCase()}${what ? '. ' + what : ''}`, button('Yes', () => yes(true), 'main'), button('No', () => yes(false))); }
const SAY = { queued: 'starts soon', running: 'running', waiting: 'waiting', paused: 'paused', done: 'done', partly: 'done, with gaps', failed: 'did not work', cancelled: 'cancelled' };
export function missionRow(m, done) {
  const n = m.steps.filter((s) => s.status === 'done').length, act = (t, w) => button(t, async () => { await window.OS.post('mission/' + m.id, { do: w }); done(); }), live = ['queued', 'running', 'waiting'].includes(m.status), why = m.why || m.steps.find((s) => s.why && s.status !== 'done')?.why || '';
  const r = line(m.title, `${m.agent.toUpperCase()}, ${SAY[m.status]}, ${n} of ${m.steps.length}${why ? '. ' + why : ''}`, ...(live ? [act('Pause', 'pause')] : []), ...(m.status === 'paused' ? [act('Resume', 'resume')] : []), ...(live || m.status === 'paused' ? [act('Cancel', 'cancel')] : []), ...(['partly', 'failed'].includes(m.status) ? [act('Try again', 'retry')] : []));
  if (live) { const b = el('div', 'bar'), i = el('i'); i.style.width = 100 * n / m.steps.length + '%'; b.append(i); r.append(b); } r.classList.add(m.agent[0]); return r;
}
