/* ARENA FRONT PAGE (2026-11-21): draws hub/arena.html?a=<id> from olympus/gate-catalog.js (C.arena, C.arenaLayout). Text only through textContent. */
(function () {
  'use strict';
  var d = document, w = window, C = w.OLYMPUS_GATE;
  function $(id) { return d.getElementById(id); }
  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function href(a) { var p = a.path || ''; return '../' + (p === '' ? 'index.html' : /\/$/.test(p) ? p + 'index.html' : p); }
  if (!C || !C.arena) { $('arList').appendChild(el('p', 'ar-empty', 'The list of apps did not load. Go back Home and try again.')); return; }
  var m = /[?&]a=([a-z]+)/.exec(w.location.search || ''), A = C.arena(m ? m[1] : '') || C.arena('nq');
  if (A.door) d.documentElement.setAttribute('data-door', A.id);
  d.title = A.name + ' · Olympus';
  /* day-olyorg 2026-12-07 (owner: "more intro screens"): each group page opens with its own <1 s flourish, then the emblem stays still:
     Trading = the market tape spinning up, Kalshi = a weather-radar sweep, Jarvis = a voice waveform, Money = the vault dial, the others = the core
     igniting (arena.css, transform / opacity only; none under reduced motion or OlyPerf 'off'). */
  (function flourish() {
    var kind = { nq: 'tape', kalshi: 'radar', jarvis: 'wave', money: 'vault', markets: 'radar', data: 'tape', agency: 'core', 'else': 'core' }[A.id] || 'core';
    var fx = el('div', 'ar-fx ar-fx-' + kind); fx.setAttribute('aria-hidden', 'true'); fx.style.setProperty('--ac', A.tone || '#9d59ee');
    var n = kind === 'tape' ? 12 : kind === 'wave' ? 14 : kind === 'vault' ? 12 : kind === 'radar' ? 3 : 2;
    for (var i = 0; i < n; i++) { var sp = el('i'); sp.style.setProperty('--i', String(i)); fx.appendChild(sp); }
    if (kind === 'radar' || kind === 'vault') fx.appendChild(el('b'));
    var top = d.querySelector('.ar-top'); if (top) top.insertBefore(fx, top.firstChild);
    d.documentElement.setAttribute('data-arena', A.id);
  }());
  $('arName').textContent = A.name; $('arLine').textContent = A.line + ' · ' + A.count + ' app' + (A.count === 1 ? '' : 's');
  var F = A.front ? (C.place ? C.place(A.front) : C.byId(A.front)) : null;   // day-olyorg: a group's front may be a SPOT (Markets & Brain = the Market Brain page)
  if (F) { var f = $('arFront'); f.href = A.frontPath ? '../' + A.frontPath : href(F); $('arFrontName').textContent = 'Open ' + (F.kind === 'spot' ? F.label : A.name) + ' (the front page)'; $('arFrontLine').textContent = F.line; f.hidden = false; f.classList.add('m3-card'); }
  var L = C.arenaLayout(A.id), box = $('arList');
  L.forEach(function (sec) {
    var list = sec.apps.filter(function (a) { return !F || a.id !== F.id; }); if (!list.length) return;
    var s = el('section', 'ar-sec'); var h = el('h2', '', sec.name); s.appendChild(h); if (sec.line) s.appendChild(el('p', '', sec.line));
    var ul = el('div', 'ar-list');
    list.forEach(function (a) {
      var it = el('a', 'ar-item'); it.href = href(a) + (a.stay ? '?stay=1' : ''); it.setAttribute('data-app', a.id);   // a retired app: ?stay=1 opens the old page itself
      var t = el('span'); t.appendChild(el('b', '', a.label)); t.appendChild(el('small', '', a.line));
      if (a.instead) t.appendChild(el('small', 'ar-now', 'Now on: ' + a.instead.label));   // the Archive door: where its content lives now
      it.appendChild(t);
      if (a.name && a.name !== a.label) it.appendChild(el('i', '', a.name));
      ul.appendChild(it);
    });
    s.appendChild(ul); box.appendChild(s);
  });
  /* day-olyorg: the group's SPOTS (the pages inside its apps the owner opens by name: the NQ chart, Market Brain, My MFFU Accounts...) */
  var SP = C.spotsOf ? C.spotsOf(A.id).filter(function (x) { return !F || x.id !== F.id; }) : [];
  if (SP.length) {
    var ss = el('section', 'ar-sec ar-spots'); ss.appendChild(el('h2', '', 'Pages inside these apps')); ss.appendChild(el('p', '', 'Opened by name: one tap'));
    var sl = el('div', 'ar-list');
    SP.forEach(function (x) { var it = el('a', 'ar-item'); it.href = '../' + x.path; it.setAttribute('data-spot', x.id); var t = el('span'); t.appendChild(el('b', '', x.label)); t.appendChild(el('small', '', x.line)); it.appendChild(t); sl.appendChild(it); });
    ss.appendChild(sl); box.insertBefore(ss, box.firstChild);
  }
  if (!box.firstChild && !F) box.appendChild(el('p', 'ar-empty', 'Nothing here yet.'));
  C.arenas.forEach(function (x) { if (x.id === A.id) return; var a = el('a', '', x.name); a.href = 'arena.html?a=' + x.id; $('arOthers').appendChild(a); });
  if (C.mapOf) { var mp = el('a', 'ar-map', 'Where is everything?'); mp.href = 'map.html'; $('arOthers').appendChild(mp); }   // day-olyorg: the map of every group
  if (C.ARCHIVE_DOOR && A.id !== 'archive') { var z = el('a', 'ar-arch', C.ARCHIVE_DOOR.name); z.href = 'arena.html?a=archive'; z.setAttribute('aria-label', 'Archive: old, duplicate and retired apps'); $('arOthers').appendChild(z); }   // day-site5
}());
