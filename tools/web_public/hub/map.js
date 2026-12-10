/* WHERE IS EVERYTHING? (day-olyorg 2026-12-07): draws hub/map.html from olympus/gate-catalog.js only (C.mapOf: the 8 groups with their live
 * apps and SPOTS; C.findPlaces + C.findActions for the search), so the map never goes stale. Text only through textContent. window.OLY_MAP (tests). */
(function () {
  'use strict';
  var d = document, w = window, C = w.OLYMPUS_GATE;
  function $(id) { return d.getElementById(id); }
  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function href(a) { var p = a.path || ''; return '../' + (p === '' ? 'index.html' : /\/$/.test(p) ? p + 'index.html' : p); }
  if (!C || !C.mapOf) { $('mpIslands').appendChild(el('p', 'mp-none', 'The map did not load. Go back Home and try again.')); return; }
  var M = C.mapOf(), byArena = {}, total = 0;
  M.forEach(function (g) { byArena[g.arena.id] = g.arena; });
  /* the islands: one per group, front page first, then its apps, then the pages inside them */
  var box = $('mpIslands'), jump = $('mpJump');
  M.forEach(function (g) {
    var x = g.arena, s = el('section', 'mp-island m3-card'); s.id = 'g-' + x.id; s.setAttribute('data-group', x.id); s.setAttribute('aria-labelledby', 'gh-' + x.id);
    s.style.setProperty('--ac', x.tone || '#9d59ee');
    var hd = el('div', 'mp-ihead'), ic = el('i', 'mp-ic', x.icon || x.name.charAt(0)); ic.setAttribute('aria-hidden', 'true');
    var h = el('h2', '', x.name); h.id = 'gh-' + x.id;
    hd.appendChild(ic); hd.appendChild(h); hd.appendChild(el('p', '', x.line)); s.appendChild(hd);
    var F = x.front ? C.place(x.front) : null;
    if (F) {
      var f = el('a', 'mp-front'); f.href = x.frontPath ? '../' + x.frontPath : href(F); f.setAttribute('data-place', F.id);
      var t = el('div'); t.appendChild(el('b', '', 'Open ' + (F.kind === 'spot' ? F.label : x.name))); t.appendChild(el('small', '', F.line)); f.appendChild(t);
      var ar = el('span', '', '›'); ar.setAttribute('aria-hidden', 'true'); f.appendChild(ar); s.appendChild(f);
    }
    /* night-d-ops 2026-12-10: the apps and pages of a group fold into one <details> (the page was ~10,000 px); the group of the link's #hash opens */
    var list = g.apps.filter(function (a) { return !F || a.id !== F.id; });
    var sp = g.spots.filter(function (x2) { return !F || x2.id !== F.id; });
    var dt = el('details', 'mp-fold'), sm = el('summary', '', 'Show ' + (list.length + sp.length) + ' apps and pages'); dt.appendChild(sm);
    dt.open = ('#g-' + x.id) === w.location.hash;
    dt.addEventListener('toggle', function () { sm.textContent = (dt.open ? 'Hide ' : 'Show ') + (list.length + sp.length) + ' apps and pages'; });
    if (dt.open) sm.textContent = 'Hide ' + (list.length + sp.length) + ' apps and pages';
    var body = dt;
    if (list.length) {
      body.appendChild(el('p', 'mp-sub', 'Apps'));
      var c1 = el('div', 'mp-chips');
      list.forEach(function (a) { var l = el('a', 'mp-chip', a.label); l.href = href(a); l.title = a.name + ': ' + a.line; l.setAttribute('data-app', a.id); c1.appendChild(l); });
      body.appendChild(c1);
    }
    if (sp.length) {
      body.appendChild(el('p', 'mp-sub', 'Pages inside'));
      var c2 = el('div', 'mp-chips');
      sp.forEach(function (x2) { var l = el('a', 'mp-chip mp-spot', x2.label); l.href = '../' + x2.path; l.title = x2.line; l.setAttribute('data-spot', x2.id); c2.appendChild(l); });
      body.appendChild(c2);
    }
    if (list.length + sp.length) s.appendChild(dt);
    var all = el('a', 'mp-all', 'The ' + x.name + ' page ›'); all.href = 'arena.html?a=' + x.id; s.appendChild(all);
    total += g.apps.length + g.spots.length;
    box.appendChild(s);
    var j = el('a', '', x.name); j.href = '#g-' + x.id; j.addEventListener('click', function () { dt.open = true; }); jump.appendChild(j);
  });
  $('mpLine').textContent = 'Olympus in ' + M.length + ' groups, ' + total + ' apps and pages. Tap any name to open it.';
  /* A to Z: every live app and every page, with its group */
  var az = $('mpAz'), rows = [];
  M.forEach(function (g) { g.apps.forEach(function (a) { rows.push({ a: a, g: g.arena }); }); g.spots.forEach(function (x) { rows.push({ a: x, g: g.arena }); }); });
  rows.sort(function (p, q) { var x = C.norm(p.a.label), y = C.norm(q.a.label); return x < y ? -1 : x > y ? 1 : 0; });
  var letter = '';
  rows.forEach(function (r) {
    var L = (C.norm(r.a.label).charAt(0) || '#').toUpperCase(); if (/[0-9]/.test(L)) L = '#';
    if (L !== letter) { letter = L; az.appendChild(el('p', 'mp-letter', L)); }
    var a = el('a', 'mp-azi'); a.href = r.a.kind === 'spot' ? '../' + r.a.path : href(r.a); a.setAttribute(r.a.kind === 'spot' ? 'data-spot' : 'data-app', r.a.id);
    a.appendChild(el('span', '', r.a.label)); a.appendChild(el('small', '', r.g.name)); az.appendChild(a);
  });
  /* the search: apps + pages (findPlaces) and the plain actions ("stop everything", "add an account") */
  var q = $('mpQ'), hits = $('mpHits');
  function search() {
    var v = (q.value || '').replace(/^\s+|\s+$/g, '').replace(/^>\s*/, ''); hits.replaceChildren();
    if (!v) return;
    var P = C.findPlaces(v, 8), A = C.findActions ? C.findActions(v, 3) : [];
    var add = function (url, label, line, where, attr, id) { var a = el('a', 'mp-hit'); a.href = url; a.setAttribute(attr, id); a.appendChild(el('b', '', label)); a.appendChild(el('small', '', line)); a.appendChild(el('em', '', where)); hits.appendChild(a); };
    P.forEach(function (p) { var g = p.kind === 'spot' ? byArena[p.arena] : C.arenaOf(p.id); add(p.kind === 'spot' ? '../' + p.path : href(p), p.label, p.line, g ? 'in ' + g.name : '', p.kind === 'spot' ? 'data-spot' : 'data-app', p.id); });
    A.forEach(function (x) { add('../' + x.path, x.label, x.line, 'a shortcut', 'data-act', x.id); });
    if (!hits.firstChild) hits.appendChild(el('p', 'mp-none', 'Nothing for "' + v + '". Try a plain word: chart, payout, brain, kalshi.'));
  }
  q.addEventListener('input', search);
  q.addEventListener('keydown', function (e) { if (e.key !== 'Enter') return; var f = hits.querySelector('a'); if (f) { e.preventDefault(); w.location.href = f.href; } });
  var m = /[?&]q=([^&]+)/.exec(w.location.search || ''); if (m) { try { q.value = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { q.value = ''; } search(); }
  w.OLY_MAP = { groups: M.length, places: rows.length, search: search };
}());
