/* What he has in his hand on the computer: the words he marked, the text he pasted, and his own key combinations. Loaded by os.js on every page the core serves.
 * hand() goes along with the next sentence ({ given }), so "explain this paragraph" means exactly the marked words. It lives in this window only, for a few minutes, and is never stored. */
(() => {
  if (window.OSHAND) return; let top = window; try { if (parent !== window && parent.DESK) top = parent; } catch (e) { /* another site's frame */ }
  const H = top.OSGIVEN = top.OSGIVEN || {}, FOR = 5 * 60e3, box = (e) => e && e.matches && e.matches('input, textarea, [contenteditable]');
  const name = () => (document.title || 'this page').split('·')[0].trim();
  let wait = 0; document.addEventListener('selectionchange', () => { clearTimeout(wait); wait = setTimeout(() => { const s = String(getSelection() || '').trim(); if (s.length > 1 && !box(document.activeElement)) H.selection = { text: s.slice(0, 40000), app: name(), at: Date.now() }; }, 120); });
  document.addEventListener('paste', (e) => { const d = e.clipboardData; if (!d) return; const t = d.getData('text/plain'), pic = [...d.items].some((i) => i.type.startsWith('image/')); if (t.length > 60 || t.includes('\n') || (pic && !t)) H.paste = { text: t.slice(0, 100000), image: pic && !t, at: Date.now() }; });
  const hand = (text) => {
    const g = {}, fresh = (x) => x && Date.now() - x.at < FOR;
    if (fresh(H.selection) && /\b(mark|highlight|select)/i.test(text)) g.selection = { text: H.selection.text, app: H.selection.app };
    if (fresh(H.paste) && /\b(past|cop(y|ied)|clipboard|this)/i.test(text)) g.paste = { text: H.paste.text, image: H.paste.image };
    return Object.keys(g).length ? g : null;
  };
  // his own key combinations: a set of steps he gave a combination ("make a shortcut ctrl alt P that ...")
  let K = {}; const load = async () => { const a = await window.OS.get('find?kind=routine'); K = {}; for (const r of a.items || []) if (r.keys) K[r.keys] = r.title; };
  const combo = (e) => { const m = [e.altKey && 'alt', e.metaKey && 'cmd', e.ctrlKey && 'ctrl', e.shiftKey && 'shift'].filter(Boolean), k = e.code.startsWith('Key') ? e.code.slice(3).toLowerCase() : e.code.startsWith('Digit') ? e.code.slice(5) : e.code === 'Space' ? 'space' : e.key.toLowerCase(); return m.length ? [...m, k].join('+') : ''; };
  addEventListener('keydown', (e) => { const n = !e.repeat && K[combo(e)]; if (!n) return; e.preventDefault(); window.OS.run('routine_run', { name: n }).then((a) => dispatchEvent(new CustomEvent('olympus:said', { detail: a }))); });
  window.OSHAND = { hand, load, combo }; if (window.OS) { load(); setInterval(() => document.hidden || load(), 60000); }
})();
