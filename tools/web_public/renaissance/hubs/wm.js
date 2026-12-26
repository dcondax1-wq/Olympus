/* The web + Market mood (d-web, wave 12-26): what the two pages share. Text goes in as text, never as markup. */
export const COL = { w: [0.30, 0.72, 1.0], a: [1.0, 0.24, 0.17], n: [0.30, 0.34, 0.40] };
export const HEX = { w: '#7FD4FF', a: '#FF8A7A', n: '#9AA4B2' };
export const day = (H, d) => H.md(d) + ', ' + d.slice(0, 4);
/** the 12 rows of the sheet: name, a bar from the middle (right = with NQ, left = against), the number. Tap = the same card as a tap in 3D. */
export function list(rows, onTap) {
  const ul = document.querySelector('[data-list]'); if (!ul) return;
  ul.textContent = '';
  for (const r of rows) {
    const li = document.createElement('li'), b = document.createElement('button'), n = document.createElement('span'), bar = document.createElement('span'), i = document.createElement('i'), e = document.createElement('em');
    b.type = 'button'; b.style.setProperty('--c', 'var(--wm-' + r.c + ')'); n.textContent = r.n; bar.className = 'wm-bar'; bar.setAttribute('aria-hidden', 'true');
    const w = Math.min(50, Math.abs(r.f) * 50); i.style.width = w + '%'; i.style.left = (r.f < 0 ? 50 - w : 50) + '%'; bar.append(i); e.textContent = r.t; b.append(n, bar, e);
    b.setAttribute('aria-label', r.n + ': ' + r.say); b.addEventListener('click', () => onTap(r)); li.append(b); ul.append(li);
  }
}
/** open the 3D card of a market from the list: close the sheet on a phone, then tap its point */
export function reach(find) {
  const more = document.querySelector('.hub-more[aria-expanded="true"]'); if (more) more.click();
  setTimeout(() => { const wait = find(true) ? 1000 : 0; setTimeout(() => { const p = find(); if (p && window.HUB && window.HUB.tapAt) window.HUB.tapAt(p[0], p[1]); }, wait); }, more ? 650 : 0);
}
/** buttons that move the slider to a week or an evening worth seeing */
export function jumps(rows) {
  const box = document.querySelector('[data-jump]'), inp = document.querySelector('.hub-scrub input'); if (!box || !inp) return;
  box.replaceChildren(...rows.map(([t, i]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.addEventListener('click', () => { inp.value = String(i); inp.dispatchEvent(new Event('input')); }); return b; }));
}
/** an on / off button behind the jump buttons */
export function toggle(text, on) {
  const box = document.querySelector('[data-jump]'); if (!box) return;
  const b = document.createElement('button'); b.type = 'button'; b.textContent = text; b.setAttribute('aria-pressed', 'false');
  b.addEventListener('click', () => { const v = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(v)); on(v); }); box.append(b);
}
