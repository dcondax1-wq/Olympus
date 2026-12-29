// THE RAIL (lane d-wall 12-26): on every data hub, the one before, a star, the one after, in the order of the wall (nq/hubs/wall.json), and which
// shelf he stands on. The pages used to say "Hub 1 / 10" by hand; with forty hubs only the list can know. No list = the page's own links stay.
const NS = 'http://www.w3.org/2000/svg', D = typeof document === 'undefined' ? null : document;   // node reads place() in the test
const el = (t, a, ...k) => { const e = D.createElement(t); for (const n in a) if (a[n] != null) e.setAttribute(n, a[n]); e.append(...k); return e; };
const pic = (d) => { const s = D.createElementNS(NS, 'svg'), p = D.createElementNS(NS, 'path'); for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v); p.setAttribute('d', d); s.append(p); return s; };
const favs = () => { try { const x = JSON.parse(localStorage.getItem('intel.v1') || '{}').fav; return Array.isArray(x) ? x : []; } catch (e) { return []; } };
/** the hub before and after this one, going round: { x, prev, next, shelf, k, n } */
export function place(wall, file) {
  const L = wall.shelves.flatMap((s) => wall.hubs.filter((h) => h.shelf === s.id)), i = L.findIndex((h) => h.href.split('/').pop() === file); if (i < 0 || L.length < 2) return null;
  const x = L[i], own = L.filter((h) => h.shelf === x.shelf); return { x, prev: L[(i - 1 + L.length) % L.length], next: L[(i + 1) % L.length], shelf: wall.shelves.find((s) => s.id === x.shelf).name, k: own.indexOf(x) + 1, n: own.length };
}
export async function rail() {
  const nav = D.querySelector('.hub-nav'); if (!nav || nav.dataset.rail) return; nav.dataset.rail = '1';
  const r = await fetch(new URL('../../nq/hubs/wall.json', import.meta.url), { cache: 'no-cache' }); if (!r.ok) return; const p = place(await r.json(), location.pathname.split('/').pop()); if (!p) return;
  const go = (h) => new URL('../' + h.href, import.meta.url).href, star = el('button', { type: 'button', class: 'hub-star', 'aria-pressed': String(favs().includes(p.x.id)), 'aria-label': `Favorite: ${p.x.name}` }, pic('M12 4l2.4 5 5.6.7-4.1 3.9 1 5.5L12 16.5l-4.9 2.6 1-5.5L4 9.7 9.6 9z'));
  star.addEventListener('click', async () => { const c = (await import('../intel/core.js?v=2')).default; c.prefs.fav(p.x.id); star.setAttribute('aria-pressed', String(c.prefs.isFav(p.x.id))); });
  Object.assign(star.style, { width: '44px', height: '44px', flex: 'none', display: 'grid', placeItems: 'center', background: 'none', border: '0', padding: '0', cursor: 'pointer', color: 'var(--hub-acc-ink, var(--hub-acc))' });
  const s = star.firstChild; Object.assign(s.style, { width: '22px', height: '22px' }); const css = el('style', {}, '.hub-star[aria-pressed="true"] svg{fill:currentColor}.hub-star:focus-visible{outline:2px solid var(--hub-acc);outline-offset:-2px;border-radius:12px}.hub-nav[data-rail] a svg{flex:none}');
  const more = nav.querySelector('.hub-more');                  // the button that opens the rest of the sheet (hubs.js fold) stays
  /* n2-looks-b: one line. Back is an arrow (its name for a screen reader), the next hub says its name, whole */
  const back = el('a', { class: 'hub-prev', href: go(p.prev), 'aria-label': `Back to ${p.prev.name}`, title: p.prev.name }, pic('M15 5l-7 7 7 7'));
  nav.replaceChildren(back, star, ...(more ? [more] : []), el('a', { class: 'hub-next', href: go(p.next) }, el('span', {}, p.next.name), pic('M9 5l7 7-7 7')));
  const soon = () => { for (const h of [p.next, p.prev]) if (/^hubs\//.test(h.href)) new Image().src = new URL('poster-' + h.href.split('/').pop().replace('.html', '.jpg'), import.meta.url).href; }; setTimeout(soon, 4000);      // the next picture is here before he goes
  D.head.append(css); seat(nav, more);
  const w = D.querySelector('.hub-where'); if (w && /Hub \d+/.test(w.textContent)) { const age = w.querySelector('.hub-strip'); w.textContent = `${p.shelf}, ${p.k} of ${p.n}`; if (age) w.append(age); }      // the Scout's age line lives in the same box
}

/* n2-looks-b: on a phone JARVIS sits in the bottom line beside More, never over the picture. The same small machine, the same sheet; the floating one rests */
function seat(nav, more) {
  if (D.body.classList.contains('hub-crawl')) return;      // the Scout has its own frame
  let n = 0; const look = () => {
    const J = window.JARVIS_ANY, M = window.JARVIS_MINI; if (!J || !J.root || !J.open || !M) { if (++n < 60) setTimeout(look, 300); return; }
    const b = D.createElement('button'); b.type = 'button'; b.className = 'hub-ask'; b.setAttribute('aria-label', 'Ask JARVIS about this page'); b.setAttribute('aria-haspopup', 'dialog');
    M.mount(b, { size: 34 }); b.addEventListener('click', () => J.root.querySelector('.b').click()); if (more) more.after(b); else nav.firstChild.after(b);
    const st = D.createElement('style'); st.textContent = '@media (max-width: 899px) { .b { display: none !important; } }'; J.root.append(st);
  }; look();
}
