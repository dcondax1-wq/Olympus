/* small tables inside 'More' for the hubs newbiz and trades: text only (textContent) */
const D = document;
const el = (t, x) => { const e = D.createElement(t); if (x != null) e.textContent = x; return e; };
/** list({ h, p, head: [..], rows: [[..]], me: (row) => bool }) before the hub arrows */
export function list(o) {
  const nav = D.querySelector('.hub-card .hub-nav'); if (!nav) return;
  const s = el('section'); s.className = 'nb-list'; s.append(el('h2', o.h)); if (o.p) s.append(el('p', o.p));
  if (o.rows) {
    const t = el('table'), h = el('thead'), b = el('tbody'), r0 = el('tr');
    for (const x of o.head) { const c = el('th', x); c.scope = 'col'; r0.append(c); }
    h.append(r0);
    for (const r of o.rows) { const tr = el('tr'); if (o.me && o.me(r)) tr.className = 'is-me'; for (const x of r) tr.append(el('td', x)); b.append(tr); }
    t.append(h, b); s.append(t);
  }
  nav.before(s);
}
export const pct = (x, d = 0) => (x == null ? 'no data' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d) + '%');
