/* What he has in his hand on the computer: the words he marked, the part of a picture he drew a box round, the text he pasted, and his own key combinations. Loaded by os.js on every page the core serves.
 * hand() goes along with the next sentence ({ given }), so "explain this paragraph" means exactly the marked words. It lives in this window only, for a few minutes, and is never stored. */
(() => {
  if (window.OSHAND) return; let top = window; try { if (parent !== window && parent.DESK) top = parent; } catch (e) { /* another site's frame */ }
  const H = top.OSGIVEN = top.OSGIVEN || {}, FOR = 5 * 60e3, box = (e) => e && e.matches && e.matches('input, textarea, [contenteditable]');
  const name = () => (document.title || 'this page').split('·')[0].trim();
  let wait = 0; document.addEventListener('selectionchange', () => { clearTimeout(wait); wait = setTimeout(() => { const s = String(getSelection() || '').trim(); if (s.length > 1 && !box(document.activeElement)) H.selection = { text: s.slice(0, 40000), app: name(), at: Date.now() }; }, 120); });
  document.addEventListener('paste', (e) => { const d = e.clipboardData; if (!d) return; const t = d.getData('text/plain'), pic = [...d.items].some((i) => i.type.startsWith('image/')); if (t.length > 60 || t.includes('\n') || (pic && !t)) H.paste = { text: t.slice(0, 100000), image: pic && !t, at: Date.now() }; });
  const hand = (text) => {
    const g = {}, fresh = (x) => x && Date.now() - x.at < FOR;
    const here = /\b(this|that|whose|pin|quote|number|call history|follow[- ]?up|here)\b/i.test(text), box_ = fresh(H.region) && (!fresh(H.selection) || H.region.at > H.selection.at);
    if (box_ && (here || /\b(part|region|box|picture)\b/i.test(text))) g.region = { file: H.region.file, box: H.region.box, look: H.region.look };
    else if (fresh(H.selection) && (here || /\b(mark|highlight|select)/i.test(text))) g.selection = { text: H.selection.text, app: H.selection.app };
    if (fresh(H.paste) && /\b(past|cop(y|ied)|clipboard|this)/i.test(text)) g.paste = { text: H.paste.text, image: H.paste.image };
    return Object.keys(g).length ? g : null;
  };
  /** a light round the control JARVIS talks about (core/tools_point.py show_control): found by its spoken name, looked at twice before it shows, it goes along with the control and goes out when the control is gone, covered or out of sight. Nothing is pressed */
  const ROLE = { button: 'button,[role=button],input[type=submit],input[type=button],summary,a.btn', field: 'input:not([type=checkbox]):not([type=radio]):not([type=submit]):not([type=button]),textarea,[contenteditable=true],[role=textbox],[role=combobox]', box: 'input,textarea', checkbox: 'input[type=checkbox],[role=checkbox]', menu: 'select,[role=menu],[aria-haspopup]', link: 'a[href],[role=link]', tab: '[role=tab],[role=radio]', switch: '[role=switch],input[type=checkbox],[aria-pressed]', slider: 'input[type=range],[role=slider]' };
  const called = (e) => [e.getAttribute('aria-label'), e.labels && e.labels[0] && e.labels[0].innerText, e.innerText, e.placeholder, e.title, e.type === 'submit' && e.value].filter(Boolean).join(' ').replace(/\s+/g, ' ').trim(), seen = (e) => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2 && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[inert],[aria-hidden=true]'); };
  let off = null; const light = (a) => {
    off && off(); const { what, kind } = a.light, W = what.toLowerCase().match(/[a-z0-9]+/g) || [], docs = [document, ...[...document.querySelectorAll('iframe')].filter(seen).map((f) => { try { return f.contentDocument; } catch (e) { return null; } }).filter(Boolean)];
    const P = docs.flatMap((d) => [...d.querySelectorAll(ROLE[kind] || Object.values(ROLE).join(','))]).filter(seen).map((e) => { const n = called(e), l = n.toLowerCase(), w = l.match(/[a-z0-9]+/g) || []; return { e, n, s: W.filter((x) => w.some((y) => y === x || y.startsWith(x))).length / W.length + (l === what.toLowerCase()) }; });
    const top = Math.max(0, ...P.map((p) => p.s)), L = P.filter((p) => p.s === top && top >= .99), no = (say) => ({ ...a, ok: false, say });
    if (!L.length) return no(`I see no ${what} ${kind} on this page.${P.length ? ` I see: ${[...new Set(P.map((p) => p.n.slice(0, 40)).filter(Boolean))].slice(0, 5).join(', ')}.` : ''}`);
    if (L.length > 1) return no(`${L.length} fit on this page: ${L.slice(0, 4).map((p) => p.n.slice(0, 50)).join('; ')}. Say its name more exactly.`);
    const t = L[0].e, d = t.ownerDocument, w = d.defaultView, calm = w.matchMedia('(prefers-reduced-motion: reduce)').matches, ring = d.createElement('div'), t0 = Date.now(); let was = '', still = 0, shown = 0; ring.className = 'os-light'; ring.setAttribute('aria-hidden', 'true');
    ring.style.cssText = `position:fixed;left:0;top:0;z-index:2147483000;pointer-events:none;box-sizing:border-box;border:3px solid #B885FF;border-radius:12px;box-shadow:0 0 0 3px rgba(0,0,0,.55),0 0 26px 4px rgba(184,133,255,.75);opacity:0;${calm ? '' : 'transition:opacity .18s ease-out;'}`;
    off = () => { off = null; ring.remove(); w.removeEventListener('keydown', esc); }; const esc = (e) => { if (e.key === 'Escape') off && off(); }; w.addEventListener('keydown', esc); t.scrollIntoView({ block: 'center', behavior: calm ? 'auto' : 'smooth' }); d.body.append(ring);
    const go = () => {
      if (!ring.isConnected) return; const r = t.getBoundingClientRect(), k = [r.left, r.top, r.width, r.height].map(Math.round).join(), inside = r.bottom > 0 && r.right > 0 && r.top < w.innerHeight && r.left < w.innerWidth, c = inside && d.elementFromPoint(Math.min(w.innerWidth - 1, Math.max(0, r.left + r.width / 2)), Math.min(w.innerHeight - 1, Math.max(0, r.top + r.height / 2)));
      still = k === was ? still + 1 : 0; was = k; if (!t.isConnected || !seen(t) || Date.now() - t0 > 9000 || (shown && (!inside || (still > 3 && c && !t.contains(c) && !c.contains(t) && !(t.labels && [...t.labels].some((l) => l.contains(c))))))) return off && off();
      if (still > 1 && inside && !shown) { shown = 1; ring.style.opacity = 1; } ring.style.transform = `translate(${r.left - 7}px,${r.top - 7}px)`; ring.style.width = r.width + 14 + 'px'; ring.style.height = r.height + 14 + 'px'; w.requestAnimationFrame(go);
    }; go(); return { ...a, say: `There: ${L[0].n.slice(0, 60) || what}. The light goes out by itself.` };
  };
  // his own key combinations: a set of steps he gave a combination ("make a shortcut ctrl alt P that ...")
  let K = {}; const load = async () => { const a = await window.OS.get('find?kind=routine'); K = {}; for (const r of a.items || []) if (r.keys) K[r.keys] = r.title; };
  const combo = (e) => { const m = [e.altKey && 'alt', e.metaKey && 'cmd', e.ctrlKey && 'ctrl', e.shiftKey && 'shift'].filter(Boolean), k = e.code.startsWith('Key') ? e.code.slice(3).toLowerCase() : e.code.startsWith('Digit') ? e.code.slice(5) : e.code === 'Space' ? 'space' : e.key.toLowerCase(); return m.length ? [...m, k].join('+') : ''; };
  addEventListener('keydown', (e) => { const n = !e.repeat && K[combo(e)]; if (!n) return; e.preventDefault(); window.OS.run('routine_run', { name: n }).then((a) => dispatchEvent(new CustomEvent('olympus:said', { detail: a }))); });
  window.OSHAND = { hand, load, combo, light, given: H }; if (window.OS) { load(); setInterval(() => document.hidden || load(), 60000); }
})();
