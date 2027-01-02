// A note opens over the living brain (owner 2027-01-02). Phone: a sheet that pulls up, the brain glows on above it; computer: a column on the right. Its words come with the reader of os/notes.js:
// every word goes in as text, nothing is written. createReader(A) -> { open(i | path), close(), shut(), on, tall, el }      A: see app.js (what it may use of the picture)
const KEY = 'n';
export function createReader(A) {
  const { h, btn, icon, X } = A, el = document.getElementById('read'), R = { on: false, i: -1, path: '', el, open, close, shut }; let turn = 0, pushed = false, N = null, down = null, from = null;
  const bar = h('div', 'bar'), grip = h('i', 'grip'), x = btn('x', null, close, { 'aria-label': 'Close the note' }), box = h('div', 'in'); x.append(icon(X)); bar.append(grip, x); el.replaceChildren(bar, box); box.tabIndex = -1;
  const notes = () => N || (N = import('../os/notes.js?v=5').then((m) => { const s = h('style', '', m.CSS); document.head.append(s); return m; }).catch((e) => { N = null; throw e; }));
  const at = (p) => `#${KEY}=${encodeURIComponent(p)}`, day = (d) => (d ? new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'long', day: 'numeric', year: 'numeric' }) : '');
  function head(i, path, title) {
    const D = A.D(), k = h('p', 'k'), hd = h('div', 'hd'); if (i >= 0) { el.style.setProperty('--c', A.hex(D.area[i])); k.append(h('i'), [D.folders[D.folder[i]][0], day(D.date[i])].filter(Boolean).join(' · ')); } else k.append(h('i'), path.includes('/') ? path.slice(0, path.lastIndexOf('/')) : 'Your notes'); hd.append(k, h('h2', '', title)); return hd;
  }
  function foot(i, path, title, src, text) {
    const D = A.D(), f = h('div', 'ft'), acts = h('div', 'acts'); if (src) { const a = h('a', 'go', /youtu/.test(src) ? 'Watch the video' : 'Open where this is from', { href: src, target: '_blank', rel: 'noopener noreferrer' }); acts.append(a); }
    acts.append(h('a', src ? 'go two' : 'go', 'Ask JARVIS about this', { href: 'more.html?q=' + encodeURIComponent(`what does my note "${title.slice(0, 90)}" say`) })); if (navigator.share && text) acts.append(btn('go two', 'Share', () => navigator.share({ title, text: text.replace(/^---\n[\s\S]*?\n---\n/, '').slice(0, 20000) }).catch(() => {}))); f.append(acts);
    if (i >= 0) { const L = D.near(i).sort((p, q) => D.links[q] - D.links[p]); if (L.length) f.append(h('h3', '', L.length > 12 ? `Linked notes, ${L.length} in all` : 'Linked notes'), ...L.slice(0, 12).map((j) => A.row(j, () => open(j)))); } return f;
  }
  async function open(what, opts = {}) {
    const D = A.D(), me = ++turn, i = typeof what === 'number' ? what : D.path.indexOf(what), path = i >= 0 ? D.path[i] : String(what || ''); if (!path) return; const title = i >= 0 ? D.title[i] : path.split('/').pop().replace(/\.md$/i, '');
    if (!R.on) from = document.activeElement; R.on = true; R.i = i; R.path = path; if (i >= 0) A.fly(i); el.hidden = false; A.lay(); void el.offsetWidth; el.classList.add('on'); document.body.classList.add('reading'); if (!opts.back) { if (location.hash === at(path)) { /* he came by this address */ } else if (pushed || location.hash.startsWith(`#${KEY}=`)) history.replaceState(history.state, '', at(path)); else { history.pushState({ sb: 1 }, '', at(path)); pushed = true; } }
    const body = h('div', 'nn'); if (i >= 0 && D.line[i]) body.append(h('p', 'wait', D.line[i])); box.replaceChildren(head(i, path, title), body); box.scrollTop = 0; tall(false); box.focus({ preventScroll: true });
    let n; try { n = await (await notes()).open(path); } catch (e) { if (me === turn) { body.append(h('p', 'none', (e && e.said) || 'The note did not load. Check the connection.')); box.append(foot(i, path, title, '', '')); } return; } if (me !== turn) return;
    const all = n.body, FIRST = 60; let k = 0; const more = btn('go two', 'Show more', () => go()), go = () => { more.remove(); const L = all.slice(k, k + FIRST * 3); k += L.length; body.append(...L); if (k < all.length) body.append(more); }; const first = all.slice(0, FIRST); k = first.length; first.slice(0, 14).forEach((e, q) => { e.classList.add('in1'); e.style.animationDelay = Math.round(q * 42) + 'ms'; }); body.replaceChildren(...first); if (k < all.length) body.append(more); if (!all.length) body.append(h('p', 'none', 'There are no words in this note yet.'));
    box.replaceChildren(head(i, path, n.title || title), body, foot(i, path, n.title || title, n.src, n.text));
  }
  /** away at once; the browser's own back step follows */
  function shut() { if (!R.on) return; turn++; R.on = false; R.i = -1; R.path = ''; el.classList.remove('on', 'tall'); document.body.classList.remove('reading'); el.style.transform = ''; const me = turn; setTimeout(() => { if (me === turn) { el.hidden = true; box.replaceChildren(); } }, A.still() ? 0 : 340); A.lay(); if (from && from.isConnected && from.focus) try { from.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
  function close() { const back = pushed; pushed = false; shut(); if (back) history.back(); else if (location.hash.startsWith(`#${KEY}=`)) history.replaceState(history.state, '', location.pathname + location.search); }
  const tall = (on) => { el.classList.toggle('tall', on); };
  box.addEventListener('scroll', () => { if (box.scrollTop > 6) tall(true); }, { passive: true });
  box.addEventListener('click', (e) => { const a = e.target.closest && e.target.closest('a[href^="#n="]'); if (!a) return; e.preventDefault(); let p = ''; try { p = decodeURIComponent(a.getAttribute('href').slice(3)); } catch (x1) { return; } open(p); });
  // the grip: down = smaller, then away; up = the whole screen
  bar.addEventListener('pointerdown', (e) => { if (e.target.closest('button') || innerWidth >= 760) return; bar.setPointerCapture(e.pointerId); down = { y: e.clientY, d: 0, was: el.classList.contains('tall') }; }); bar.addEventListener('pointermove', (e) => { if (!down) return; down.d = e.clientY - down.y; el.style.transition = 'none'; el.style.transform = `translateY(calc(${down.was ? '0px' : 'var(--peek)'} + ${Math.max(down.was ? 0 : -140, down.d)}px))`; });
  const up = () => { if (!down) return; const { d, was } = down; down = null; el.style.transition = el.style.transform = ''; if (Math.abs(d) < 8) tall(!was); else if (d < -40) tall(true); else if (d > 90 && !was || d > 320) close(); else if (d > 60 && was) { tall(false); box.scrollTop = 0; } }; bar.addEventListener('pointerup', up); bar.addEventListener('pointercancel', up);
  addEventListener('popstate', () => { if (R.on && !location.hash.startsWith(`#${KEY}=`)) { pushed = false; shut(); } }); return R;
}
