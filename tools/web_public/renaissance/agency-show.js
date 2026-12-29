/* The Agency tab's samples (wave 12-26): ../agency/demos/summary.json (written by tools/agency_demos_build.py, the best first) -> large moving
   pictures. A new sample appears here by itself once its folder is in. Text only through textContent; the films and the full screen: demos/show.js. */
(function () {
  'use strict';
  var box = document.getElementById('ab-shows'), all = document.getElementById('shows-all'), UP = '../agency/demos/', OK = /^[a-z0-9][\w./-]*$/i;
  if (!box) return;
  function path(p) { return typeof p === 'string' && OK.test(p) && p.indexOf('..') < 0 ? p : ''; }
  function el(tag, text) { var e = document.createElement(tag); if (text) e.textContent = text; return e; }
  function one(d, n) {
    var li = el('div'), a = el('a'), pic = el('picture'), wide = el('source'), im = el('img'), id = path(d.id);
    if (!id || !path(d.phone)) return null;
    li.className = 'ab-one';
    a.className = 'shot'; a.href = UP + id + '/'; a.setAttribute('data-show', id); a.setAttribute('aria-label', 'Open the ' + String(d.trade).toLowerCase() + ' sample');
    if (path(d.film_phone)) a.setAttribute('data-film-phone', d.film_phone);
    if (path(d.film_wide)) a.setAttribute('data-film-wide', d.film_wide);
    wide.media = '(min-width: 700px)'; wide.srcset = UP + (path(d.wide) || d.phone);
    im.alt = ''; im.decoding = 'async'; if (n > 1) im.loading = 'lazy'; im.src = UP + d.phone;
    pic.append(wide, im); a.append(pic); li.append(a, el('b', d.trade), el('span', d.line));
    return li;
  }
  fetch(UP + 'summary.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
    var list = j && Array.isArray(j.demos) ? j.demos : [];
    if (!list.length) throw 0;
    box.replaceChildren.apply(box, list.map(one).filter(Boolean));
    all.textContent = 'All ' + list.length;
    if (window.SHOW) window.SHOW.wire(box);
  }).catch(function () { box.style.minHeight = '0'; box.replaceChildren(); });
})();
