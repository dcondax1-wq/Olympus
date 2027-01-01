/* The core serves every page with this file (core/server.py). window.OS = the way to the core; inside the desk it also tells the desk which page is open. Without the core none of this loads. */
(() => {
  const agent = new URLSearchParams(location.search).get('a') || 'jarvis';
  const call = async (path, body) => {
    try {
      const r = await fetch('/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Olympus': window.OLYMPUS_KEY }, body: JSON.stringify(body) } : {});
      const a = await r.json(); if (r.status === 403 && /Reload it/.test(a.say || '') && !sessionStorage.getItem('os.again')) { sessionStorage.setItem('os.again', '1'); location.reload(); } else if (r.ok) sessionStorage.removeItem('os.again'); if ((a.did || body?.tool) === 'room_open' && a.room) (window.DESK || desk)?.open(a.room);          // "open the planner" really opens it
      return a;
    } catch (e) { return { ok: false, off: true, say: 'Olympus is not answering on this computer. It starts again by itself; if not, open it once more.' }; }
  };
  const OS = window.OS = { agent, get: (p) => call(p), post: call, run: (tool, args) => call('run', { tool, args: args || {}, agent }), say: (text) => { const given = window.OSHAND?.hand(text); return call('say', { text, agent, ...(given ? { given } : {}) }).then((a) => (a && a.light && window.OSHAND ? window.OSHAND.light(a) : a)); } };
  OS.el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  OS.ago = (t) => { const s = Math.max(0, Date.now() / 1000 - t); return s < 60 ? 'now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : new Date(t * 1000).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); };
  if (/\/os\//.test(location.pathname)) window.JARVIS_ANY = window.JARVIS_ANY || 1;          // no floating JARVIS button here: he is on top
  dispatchEvent(new CustomEvent('olympus:os', { detail: OS }));
  let desk = null; try { desk = parent !== window && parent.DESK; } catch (e) { /* another site's frame */ }
  if (desk) {                                              // the desk has the rooms, the agents and the light switch: the page's own copies go
    const css = document.createElement('style'); css.textContent = 'nav.tabbar, nav.oc-tabbar, .m-side, [data-theme-slot] { display: none !important; } .rm-top > a.rm-ic[href="home.html"] { visibility: hidden; }'; document.head.append(css);
    let out = false; const real = Object.getOwnPropertyDescriptor(Document.prototype, 'hidden').get;                  // a page behind another rests exactly as in a hidden tab
    Object.defineProperty(document, 'hidden', { get: () => out || real.call(document) }); Object.defineProperty(document, 'visibilityState', { get: () => (document.hidden ? 'hidden' : 'visible') });
    OS.seen = (on) => { if (out === !on) return; out = !on; document.dispatchEvent(new Event('visibilitychange')); };
    desk.follow(window); addEventListener('hashchange', () => desk.follow(window));
    addEventListener('keydown', (e) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); desk.search(); } });
  }
  const here = document.currentScript ? document.currentScript.src : location.origin + '/renaissance/os/os.js', add = (f) => { const j = document.createElement('script'); j.src = new URL(f, here).href; j.async = true; document.head.append(j); };
  add('hand.js?v=2'); add('journal.js?v=4');          // what he does here goes into his Obsidian notes
  const room = document.getElementById('jhud');
  if (!desk && !window.DESK && !document.getElementById('stage')) import('./news.js?v=1').then((m) => m.start(OS)).catch(() => {});          // a page on its own: what JARVIS says by himself is shown there (the desk and JARVIS start it themselves)
  if (room) import('./jarvis-plus.js?v=21').then((m) => m.mount(window.JHOME, OS)).catch(() => { /* the JARVIS page works without it */ });
})();
