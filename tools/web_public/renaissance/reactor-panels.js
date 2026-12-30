/* THE TWO HEAD PANELS of the reactor on a computer, as his October home had them: left SYSTEM CORE (the bars of the computer JARVIS runs on), right the clock
 * with the day's money. mountPanels(host) -> { left, right, stats(s), money(list), stop() }. Numbers: reactor-stats.js; a number that did not come is "--". */
import { upFor } from './reactor-stats.js?v=1';
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const ROWS = [['CPU', 'cpu', 'Processor'], ['RAM', 'ram', 'Memory'], ['DISK', 'disk', 'Disk'], ['POWER', 'battery', 'Battery']];
export function mountPanels(host, open) {
  const left = el('section', 'rx-sys'), right = el('section', 'rx-sys rx-now'), h = el('h2', '', 'System core'), tag = el('span', 'tag'), rows = {}, all = el('div', 'rx-gauges'); left.setAttribute('aria-label', 'The computer JARVIS runs on'); h.append(tag); left.append(h, all);
  for (const [name, k, long] of ROWS) { const r = el('div', 'bar'), i = el('i'), b = el('b'), v = el('strong', '', '--'); r.setAttribute('role', 'img'); i.append(b); r.append(el('span', '', name), i, v); all.append(r); rows[k] = { r, b, v, long }; }
  const h2 = el('h2', '', 'Today'), day = el('span', 'tag'), clk = el('time', 'clk'), sec = el('small'), hm = el('b'), list = el('div', 'mon'), two = el('div', 'two'); two.hidden = true; for (const [id, t] of [['planner', 'Planner'], ['news', 'News']]) { const b = el('button', '', t); b.type = 'button'; b.addEventListener('click', () => open && open(id)); two.append(b); } clk.append(hm, sec); h2.append(day); right.append(h2, clk, list, two); host.append(left, right);
  const tick = () => { if (document.hidden) return; const n = new Date(), f = (o) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', ...o }).format(n); hm.textContent = f({ hour: 'numeric', minute: '2-digit' }); sec.textContent = String(n.getSeconds()).padStart(2, '0') + ' ET'; day.textContent = f({ weekday: 'short', month: 'short', day: 'numeric' }); }; tick(); const timer = setInterval(tick, 1000);
  return {
    left, right, more(on) { two.hidden = !on; }, slim(on) { left.classList.toggle('slim', on); right.classList.toggle('slim', on); },
    stats(s) {
      left.classList.toggle('off', !s.on); tag.textContent = s.on ? (s.name || 'This computer') : s.asked ? 'not connected' : 'asking…'; tag.dataset.on = s.on ? '1' : '0'; tag.title = s.on && s.up !== null ? 'on for ' + upFor(s.up) : '';
      for (const [, k] of ROWS) { const x = rows[k], v = s.on ? s[k] : null, p = v === null ? 0 : Math.round(v); x.r.classList.toggle('none', v === null); x.r.classList.toggle('hot', v !== null && (k === 'battery' ? v <= 15 : v >= 90)); x.b.style.transform = `scaleX(${p / 100})`; x.r.style.setProperty('--p', p / 100); x.v.textContent = v === null ? '--' : p + '%'; x.r.setAttribute('aria-label', `${x.long}: ${v === null ? 'no number' : p + ' percent'}`); }
    },
    money(l) { list.textContent = ''; for (const m of l) { const r = el('button', 'row'); r.type = 'button'; r.dataset.tone = m.tone; r.append(el('span', '', m.name), el('b', '', m.big), el('small', '', String(m.sub || '').replace(/ to first payout$/, ' to go'))); r.title = m.sub || ''; r.addEventListener('click', m.tap); list.append(r); } },
    stop() { clearInterval(timer); left.remove(); right.remove(); },
  };
}
