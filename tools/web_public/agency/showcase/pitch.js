/* The personal page (showcase/index.html#b=<name>&t=<trade>&w=<town>) and the link maker (make.html). lane a-site, 2026-12-26.
   Reads the three words after the #, writes them into the page as text, picks the trade's own words and sample. Sends and stores nothing. */
(function () {
  'use strict';
  var d = document, $ = function (s) { return d.querySelector(s); };
  function read() { var q = {}; location.hash.slice(1).split('&').forEach(function (p) { var i = p.indexOf('='); if (i > 0) try { q[p.slice(0, i)] = decodeURIComponent(p.slice(i + 1).replace(/\+/g, ' ')).trim().slice(0, 40); } catch (e) { /* a broken link: the plain page */ } }); return q; }
  function hash(q) { return '#' + ['b', 't', 'w'].filter(function (k) { return q[k]; }).map(function (k) { return k + '=' + encodeURIComponent(q[k]); }).join('&'); }

  if ($('#trades')) {
    var q = read(), T = {}; try { T = JSON.parse($('#trades').textContent); } catch (e) { /* the general page stays */ }
    var k = (q.t || '').toLowerCase(), own = function (o, n) { return o && Object.prototype.hasOwnProperty.call(o, n) ? o[n] : null; };
    var kd = own(T.kind, k), nc = kd && own(T.niche, kd.n), x = nc ? { one: k === 'hvac' ? 'heating and air company' : k, wants: nc.wants, why: nc.why, demo: kd.demo } : null;
    if (q.b) { $('#who').textContent = q.b + ', your'; d.title = q.b + ': your lights are on'; }
    if (q.w) $('#town').textContent = ', made for ' + q.w;
    var more = (q.w ? '&town=' + encodeURIComponent(q.w) : '') + (x ? '&trade=' + encodeURIComponent(x.one.charAt(0).toUpperCase() + x.one.slice(1)) : '');
    d.querySelectorAll('a[data-start]').forEach(function (a) { a.setAttribute('data-more', more); a.href = a.getAttribute('href').replace(/#.*/, '') + (q.b || more ? '#b=' + encodeURIComponent(q.b || '') + more : ''); });
    if (x) {
      $('#want-h').textContent = 'What ' + (/^[aeio]/i.test(x.one) ? 'an ' : 'a ') + x.one + "'s customers look for first"; $('#why').textContent = x.why;
      var ol = $('#wants'); ol.textContent = ''; x.wants.forEach(function (w) { var li = d.createElement('li'); li.textContent = w; ol.appendChild(li); });
      if (x.demo && /^[a-z0-9-]+$/.test(x.demo.id)) { var a = $('#demo .demo'); if (a.hasAttribute('href')) a.setAttribute('href', '../demos/' + x.demo.id + '/'); a.querySelector('img').src = (x.demo.pic.slice(0, 4) === 'img/' ? '../launch/' : '') + x.demo.pic; a.querySelector('img').alt = x.demo.label + ' sample site on a phone'; a.querySelector('b').textContent = x.demo.label; a.querySelector('.what').textContent = x.demo.line; }
    }
    window.addEventListener('hashchange', function () { if (/[#&]b=/.test(location.hash)) location.reload(); });
  }

  var f = $('#make');
  if (f) {
    var start = read(), said = $('#said'); ['b', 't', 'w'].forEach(function (k) { if (start[k]) f.elements[k].value = start[k]; });
    var home = ''; fetch('brand.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (b) { var u = String(b.site_url || ''); if (/^https:\/\//.test(u) && !/example\./.test(u)) home = u.replace(/\/?$/, '/hello/'); else $('#where').hidden = false; paint(); }).catch(function () { $('#where').hidden = false; });
    var url = function () { return new URL((home || 'index.html') + hash({ b: f.elements.b.value.trim(), t: f.elements.t.value, w: f.elements.w.value.trim() }), location.href).href.replace('index.html#', '#'); };
    var paint = function () { var u = url(), n = f.elements.b.value.trim() || 'your business'; $('#link').textContent = u; $('#open').href = u; $('#msg').textContent = 'Hi, here is the page I told you about for ' + n + ':\n' + u + '\n\nTap the shop with your name on it, then scroll. If you like it, I make you a real sample, free. If not, tell me and I leave you alone.'; };
    f.addEventListener('input', paint); f.addEventListener('change', paint); f.addEventListener('submit', function (e) { e.preventDefault(); }); paint();
    var copy = function (t, what) { var no = function () { said.textContent = 'Press and hold the text to copy it.'; }; if (!f.elements.b.value.trim()) { said.textContent = 'Type the business name first.'; f.elements.b.focus(); return; } if (navigator.clipboard) navigator.clipboard.writeText(t).then(function () { said.textContent = what + ' copied.'; }, no); else no(); };
    $('#copy').addEventListener('click', function () { copy($('#link').textContent, 'Link'); }); $('#copymsg').addEventListener('click', function () { copy($('#msg').textContent, 'Message'); });
  }
})();
