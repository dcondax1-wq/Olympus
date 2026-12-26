/* Sample client sites, part two: the plumbing all six share. Classic script in <head>, not deferred, so the light / dark choice is there
 * before the first paint. A client's site stands alone: own key, own button, nothing from the owner's app is loaded here.
 *   theme        <html data-t="light|dark">; the phone's own setting until the visitor taps [data-theme-slot]'s button
 *   make it theirs  ?biz= (or ?name=)&city=&tel= : same links as the older demos; carried along to the site's other pages. Text only.
 *   booking      [data-book="Service"] opens <dialog id="book">; sending it only shows the thank-you. Nothing leaves the phone.
 *   opening hours  [data-hours='[["Mon",6,21],...]'] (Sun first, null = closed) says open or closed by the visitor's clock
 *   site.still(host)  shows the picture a scene keeps for phones without WebGL (loaded only then)
 *   range fill   input.rng keeps --p in step                                                                                     */
(function () {
  'use strict';
  var D = document, W = window, H = D.documentElement, K = 'site.theme', mq = W.matchMedia('(prefers-color-scheme: dark)');
  function saved() { try { return localStorage.getItem(K); } catch (e) { return null; } }
  function pick() { var u = /[?&]theme=(light|dark)/.exec(location.search), s = saved(); return u ? u[1] : s === 'light' || s === 'dark' ? s : mq.matches ? 'dark' : 'light'; }
  function set(t) {
    H.setAttribute('data-t', t); H.style.colorScheme = t;
    var b = D.querySelector('.thm'); if (b) { b.setAttribute('aria-label', t === 'dark' ? 'Switch to light' : 'Switch to dark'); b.innerHTML = t === 'dark' ? SUN : MOON; }
    if (D.body) { var m = D.querySelector('meta[name="theme-color"]'); if (m) m.content = getComputedStyle(D.body).backgroundColor; }
    try { W.dispatchEvent(new CustomEvent('site:theme', { detail: t })); } catch (e) { /* */ }
  }
  var A = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">',
    SUN = A + '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M5.5 18.5l1.4-1.4M17.1 6.9l1.4-1.4"/></svg>',
    MOON = A + '<path d="M19.6 14.6A8 8 0 0 1 9.4 4.4a8 8 0 1 0 10.2 10.2Z"/></svg>';
  set(pick()); mq.addEventListener && mq.addEventListener('change', function () { if (!saved()) set(pick()); });
  W.site = { calm: W.matchMedia('(prefers-reduced-motion: reduce)').matches, still: function (h) { var i = h.querySelector('[data-still]'); h.classList.remove('on'); if (i) { i.src = i.getAttribute('data-still'); i.hidden = false; } }, usd: function (n) { return '$' + Math.round(n).toLocaleString('en-US'); } };
  function all(s, f, r) { Array.prototype.forEach.call((r || D).querySelectorAll(s), f); }

  function theirs() {
    var q = new URLSearchParams(location.search), keep = new URLSearchParams();
    function clean(v, n) { return String(v || '').replace(/[\u0000-\u001f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, n); }
    var biz = clean(q.get('biz') || q.get('name'), 40), city = clean(q.get('city') || q.get('town'), 30), tel = String(q.get('tel') || q.get('phone') || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, '');
    if (biz) {
      keep.set('biz', biz); all('[data-biz]', function (e) { e.textContent = biz; });
      all('[data-strip]', function (e) { e.textContent = 'Sample made for ' + biz + '. Prices and times are placeholders.'; });
      D.title = biz + ' · sample site';
    }
    if (city) { keep.set('city', city); all('[data-city]', function (e) { e.textContent = city; }); }
    if (tel.length === 10) {
      keep.set('tel', tel);
      all('a[href^="tel:"]', function (a) { a.href = 'tel:+1' + tel; all('[data-tel]', function (s) { s.textContent = '(' + tel.slice(0, 3) + ') ' + tel.slice(3, 6) + '-' + tel.slice(6); }, a); });
    }
    if (String(keep)) all('a[href]', function (a) { var h = a.getAttribute('href'); if (/^(\.\/|[\w-]+\.html)(#.*)?$/.test(h)) a.setAttribute('href', h.replace(/(#.*)?$/, function (x) { return '?' + keep + x; })); });
  }

  function hours() {
    all('[data-hours]', function (e) {
      var h; try { h = JSON.parse(e.getAttribute('data-hours')); } catch (x) { return; }
      var n = new Date(), d = n.getDay(), t = n.getHours() + n.getMinutes() / 60, o = h[d];
      function c(v) { var a = Math.floor(v), m = Math.round((v - a) * 60); return (a % 12 || 12) + (m ? ':' + ('0' + m).slice(-2) : '') + (a % 24 < 12 ? ' am' : ' pm'); }
      var N = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], s;
      if (o && t >= o[0] && t < o[1]) s = 'Open now, until ' + c(o[1]);
      else if (o && t < o[0]) s = 'Opens today at ' + c(o[0]);
      else for (var i = 1; i < 8; i++) { var k = (d + i) % 7; if (h[k]) { s = 'Closed now. Opens ' + (i === 1 ? 'tomorrow' : N[k]) + ' at ' + c(h[k][0]); break; } }
      e.textContent = s; e.setAttribute('data-open', o && t >= o[0] && t < o[1] ? '1' : '0');
    });
  }

  function booking() {
    var g = D.getElementById('book'); if (!g) return;
    var form = g.querySelector('form'), done = g.querySelector('.done'), day = form.querySelector('[type=date]');
    function iso(x) { return x.getFullYear() + '-' + ('0' + (x.getMonth() + 1)).slice(-2) + '-' + ('0' + x.getDate()).slice(-2); }
    if (day) { var t = new Date(), open = g.getAttribute('data-days') || '0123456', names = ['Sundays', 'Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays', 'Saturdays'];
      do t.setDate(t.getDate() + 1); while (open.indexOf(t.getDay()) < 0); day.min = iso(new Date()); day.value = iso(t);
      day.addEventListener('input', function () { var x = day.value ? new Date(day.value + 'T12:00').getDay() : -1; day.setCustomValidity(x >= 0 && open.indexOf(x) < 0 ? 'We are closed on ' + names[x] + '. Please pick another day.' : ''); if (x >= 0 && day.reportValidity) day.reportValidity(); }); }
    var tl = form.elements.tel, ten = function () { tl.setCustomValidity(tl.value && tl.value.replace(/\D/g, '').length < 10 ? 'We need all 10 digits to call you back.' : ''); };
    if (tl) { tl.addEventListener('input', ten); ten(); }
    W.site.book = function (want, extra) {
      form.hidden = false; done.hidden = true; var s = form.elements.what;
      if (want && s) { if (![].some.call(s.options, function (o) { return o.value === want; })) s.add(new Option(want, want)); s.value = want; }
      var x = g.querySelector('[data-extra]'); if (x) { x.textContent = extra || ''; x.hidden = !extra; }
      g.showModal ? g.showModal() : g.setAttribute('open', ''); var h = g.querySelector('h2'); if (h) { h.tabIndex = -1; h.style.outline = 'none'; h.focus({ preventScroll: true }); }
    };
    D.addEventListener('click', function (e) {
      var b = e.target.closest('[data-book]'); if (b) { e.preventDefault(); W.site.book(b.getAttribute('data-book'), b.getAttribute('data-with')); }
      if (e.target === g || e.target.closest('[data-close]')) g.close ? g.close() : g.removeAttribute('open');
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault(); var v = function (n) { return form.elements[n] && form.elements[n].value || ''; }, d = v('day') && new Date(v('day') + 'T12:00');
      var o = done.querySelector('[data-echo]'); if (o) o.textContent = [v('what'), d ? d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }) : '', v('time')].filter(Boolean).join(', ');
      form.hidden = true; done.hidden = false; done.querySelector('h3').focus();
    });
  }

  function ready() {
    var s = D.querySelector('[data-theme-slot]');
    if (s) { var b = D.createElement('button'); b.type = 'button'; b.className = 'thm'; s.appendChild(b); b.addEventListener('click', function () { var t = H.getAttribute('data-t') === 'dark' ? 'light' : 'dark'; try { localStorage.setItem(K, t); } catch (e) { /* */ } set(t); }); }
    set(H.getAttribute('data-t'));
    theirs(); hours(); booking();
    var fill = function (r) { r.style.setProperty('--p', (100 * (r.value - r.min) / (r.max - r.min)).toFixed(2) + '%'); }; W.site.fill = fill;
    all('input.rng', fill); D.addEventListener('input', function (e) { if (e.target.classList && e.target.classList.contains('rng')) fill(e.target); });
    all('[data-year]', function (e) { e.textContent = new Date().getFullYear(); });
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', ready); else ready();
})();
