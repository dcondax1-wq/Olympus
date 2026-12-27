/* AGENCY demo sites: the page's own buttons (agency/demos/demo.js, classic script, defer). Works with or without the 3D:
 *  - [data-book]      opens the booking sheet (<dialog id="book">); sending it shows a thank-you: nothing leaves the phone (demo)
 *  - .pick buttons    in a [data-group] row: one pressed at a time; the 2D picture shows [data-for="group:value"] layers; fires
 *                     window 'demo:pick' {group, value} for the 3D scene; window.DEMO_PICKS holds the current choices
 *  - input[data-ba]   the before / after slider: --ba on the stage (0..1, the 2D picture's clip) + window 'demo:ba' {value}
 *  - [data-note]      a pick's one-line note goes into the row's .pick-note
 *  - ?biz= (or ?name=)&city=&tel=  "Make it theirs" (the gallery builds the link): the prospect's business name, town and phone replace the made-up
 *                     ones ([data-biz], [data-city], every tel: link); the strip then says "Sample site for <name>", reviews are marked as
 *                     samples, made-up ratings / trust numbers / licence lines become "Sample: ..." placeholders
 *                     ([data-sample], [data-hide-personal]). Text only (textContent), lengths capped, nothing stored or sent.
 */
(function () {
  'use strict';
  var D = document, W = window;
  W.DEMO_PICKS = W.DEMO_PICKS || {};
  (function personalise() {
    var q; try { q = new URLSearchParams(location.search); } catch (e) { return; }
    var clean = function (v, n) { return String(v || '').replace(/[\u0000-\u001f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, n); };
    var biz = clean(q.get('biz') || q.get('name'), 40), city = clean(q.get('city') || q.get('town'), 30), tel = String(q.get('tel') || q.get('phone') || '').replace(/[^0-9+]/g, '').slice(0, 16);
    var each = function (sel, f) { var l = D.querySelectorAll(sel); for (var i = 0; i < l.length; i++) f(l[i]); };
    if (biz) {
      each('[data-biz]', function (e) { e.textContent = biz; });
      each('[data-fict]', function (e) { e.textContent = '(sample site)'; });
      each('[data-strip]', function (e) { e.textContent = 'Sample site for ' + biz; });
      each('[data-reviews]', function (e) { e.textContent = 'Your real reviews go here'; });
      // made-up numbers and claims never sit next to a real business's name: placeholders instead, the trust strip hidden
      each('[data-sample]', function (e) { e.textContent = e.getAttribute('data-sample'); });
      each('[data-hide-personal]', function (e) { e.hidden = true; });
      D.title = biz + ' · sample site';
      each('.logo[aria-label]', function (e) { e.setAttribute('aria-label', biz + ', top of page'); });
      D.documentElement.setAttribute('data-personal', '1');
    }
    if (city) each('[data-city]', function (e) { e.textContent = city; });
    var digits = tel.replace(/\D/g, '');
    if (digits.length >= 7) {
      var us = digits.length === 10 ? digits : digits.length === 11 && digits[0] === '1' ? digits.slice(1) : '';
      var shown = us ? '(' + us.slice(0, 3) + ') ' + us.slice(3, 6) + '-' + us.slice(6) : tel;
      var href = 'tel:' + (us ? '+1' + us : tel);
      each('a[href^="tel:"]', function (a) { a.setAttribute('href', href); var t = a.lastChild;
        if (t && t.nodeType === 3 && /\(555\) 010-\d{4}/.test(t.nodeValue)) t.nodeValue = t.nodeValue.replace(/\(555\) 010-\d{4}/, shown); });
    }
  })();
  (function theme() {   // light / dark: <html data-own="light|dark"> is the look the site was drawn in, data-t is what shows now
    var H = D.documentElement, strip = D.querySelector('.demo-strip'), own = H.getAttribute('data-own'); if (!strip || !own) return;
    var b = D.createElement('button'), end = D.createElement('span'), a = strip.querySelector('a'), S = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
    var now = function () { return H.getAttribute('data-t') || own; };
    var paint = function () { var dark = now() === 'dark'; b.setAttribute('aria-label', dark ? 'Switch to light' : 'Switch to dark');
      b.innerHTML = S + (dark ? '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M5.5 18.5l1.4-1.4M17.1 6.9l1.4-1.4"/>' : '<path d="M19.6 14.6A8 8 0 0 1 9.4 4.4a8 8 0 1 0 10.2 10.2Z"/>') + '</svg>'; };
    b.type = 'button'; b.className = 'thm'; end.className = 'end'; if (a) end.appendChild(a); end.appendChild(b); strip.appendChild(end); paint();
    b.addEventListener('click', function () { var t = now() === 'dark' ? 'light' : 'dark'; H.setAttribute('data-t', t); try { localStorage.setItem('site.theme', t); } catch (e) { /* private mode */ } paint(); });
  })();
  function fire(name, detail) { try { W.dispatchEvent(new CustomEvent(name, { detail: detail })); } catch (e) { /* old browser */ } }
  function show(group, value) {
    var all = D.querySelectorAll('[data-for^="' + group + ':"]');
    for (var i = 0; i < all.length; i++) all[i].style.display = all[i].getAttribute('data-for') === group + ':' + value ? '' : 'none';
  }
  var rows = D.querySelectorAll('[data-group]');
  Array.prototype.forEach.call(rows, function (row) {
    var g = row.getAttribute('data-group'), note = D.querySelector('[data-note-for="' + g + '"]');
    function pick(b, quiet) {
      Array.prototype.forEach.call(row.querySelectorAll('.pick'), function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      var v = b.getAttribute('data-value'); W.DEMO_PICKS[g] = v; show(g, v);
      if (note) note.textContent = b.getAttribute('data-note') || '';
      if (!quiet) fire('demo:pick', { group: g, value: v });
    }
    row.addEventListener('click', function (e) { var b = e.target.closest('.pick'); if (b && row.contains(b)) pick(b); });
    var first = row.querySelector('.pick[aria-pressed="true"]') || row.querySelector('.pick');
    if (first) pick(first, true);
  });
  Array.prototype.forEach.call(D.querySelectorAll('input[data-ba]'), function (inp) {
    var st = D.querySelector(inp.getAttribute('data-ba'));
    function set() { var v = (+inp.value || 0) / 100; W.DEMO_PICKS.ba = v; if (st) st.style.setProperty('--ba', v); fire('demo:ba', { value: v }); }
    inp.addEventListener('input', set); set();
  });
  var dlg = D.getElementById('book');
  if (dlg) {
    var form = dlg.querySelector('form'), done = dlg.querySelector('.done'), opener = null;
    D.addEventListener('click', function (e) {
      var b = e.target.closest('[data-book]');
      if (b) { e.preventDefault(); opener = b; if (form) form.hidden = false; if (done) done.hidden = true;
        var sel = dlg.querySelector('[name="what"]'), want = b.getAttribute('data-book');
        if (sel && want) sel.value = want;
        if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', ''); }
      if (e.target.closest('[data-close]')) { e.preventDefault(); if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); }
    });
    dlg.addEventListener('close', function () { if (opener && opener.focus) opener.focus(); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg && dlg.close) dlg.close(); });   // a tap on the dim backdrop
    if (form) form.addEventListener('submit', function (e) {
      e.preventDefault(); if (!form.reportValidity || form.reportValidity()) { form.hidden = true; if (done) { shopText(); done.hidden = false; var h = done.querySelector('h3'); if (h) h.focus(); } }
    });
    // [data-shop-text]: the message the shop's phone would show, made from what was just typed (text only, nothing is sent or kept)
    var shopText = function () {
      var out = dlg.querySelector('[data-shop-text]'); if (!out) return;
      var v = function (n) { var f = form.elements[n]; return f && f.value ? String(f.value).slice(0, 60) : ''; };
      var d = v('day'), dt = d ? new Date(d + 'T12:00:00') : null;
      var when = [dt && !isNaN(dt) ? dt.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' }) : '', v('time')].filter(Boolean).join(', ');
      out.textContent = 'New booking: ' + [v('what'), when, v('n') ? 'Table for ' + v('n') : '', v('car'), v('addr'), v('name'), v('tel')].filter(Boolean).join('. ') + '.';
    };
    var day = dlg.querySelector('input[type="date"]');
    if (day) { var iso = function (x) { return x.getFullYear() + '-' + ('0' + (x.getMonth() + 1)).slice(-2) + '-' + ('0' + x.getDate()).slice(-2); }, t = new Date(), shut = (dlg.getAttribute('data-closed') || '').split(',').filter(Boolean).map(Number);
      t.setDate(t.getDate() + 1); day.min = iso(t); while (shut.indexOf(t.getDay()) >= 0) t.setDate(t.getDate() + 1); day.value = iso(t);
      day.addEventListener('input', function () { var d = day.value ? new Date(day.value + 'T12:00:00') : null; day.setCustomValidity(d && shut.indexOf(d.getDay()) >= 0 ? 'We are closed on ' + d.toLocaleDateString('en-US', { weekday: 'long' }) + 's. Pick another day.' : ''); }); }   // tomorrow on the visitor's own calendar, late in the evening too
    var tl = form && form.elements.tel, ten = function () { tl.setCustomValidity(tl.value && tl.value.replace(/\D/g, '').length < 10 ? 'We need all 10 digits to call you back.' : ''); };
    if (tl) { tl.addEventListener('input', ten); ten(); }
  }
  /* demoArt: the touchable picture (roofer, detailer, restaurant). The art is our own renders (agency/demos_art/), a scene.js draws it on one 2D
   * canvas over the still picture. o = { host, ready: Promise, draw(ctx, w, h, t, dt) -> true while it must keep drawing, drag(x, y, phase) 0..1,
   * keys(dx) }. Draws only while on screen and in a visible tab; a sideways drag is ours, an up-down swipe scrolls the page. */
  W.demoArt = function (o) {
    var host = D.querySelector(o.host || '#stage'); if (!host || host.dataset.three === 'on') return null;
    var reduce = !!(W.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    var cv = D.createElement('canvas'), cx = cv.getContext('2d', { alpha: false }), on = true, run = false, last = 0, w = 0, h = 0, live = false;
    if (!cx) { host.dataset.three = 'fail'; return null; }
    cv.className = 'stage-gl'; cv.setAttribute('aria-hidden', 'true'); cv.style.touchAction = o.free ? 'none' : 'pan-y';
    var api = { reduce: reduce, host: host, canvas: cv, setAuto: function (v) { api.auto = !reduce && !!v; }, auto: !reduce, kick: kick };
    function size() { var k = Math.min(W.devicePixelRatio || 1, 2); w = host.clientWidth; h = host.clientHeight;
      cv.width = Math.round(w * k); cv.height = Math.round(h * k); cx.setTransform(k, 0, 0, k, 0, 0); if (o.size) o.size(w, h, k); kick(); }
    function tick(t) { run = false; if (!live || !on || D.hidden || !w) return; var dt = Math.min(.05, (t - (last || t)) / 1000); last = t; if (o.draw(cx, w, h, t / 1000, dt, api)) kick(); else last = 0; }
    function kick() { if (!run) { run = true; requestAnimationFrame(tick); } }
    var at = null, pt = function (e) { var r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
    cv.addEventListener('pointerdown', function (e) { at = e.pointerId; try { cv.setPointerCapture(at); } catch (x) { /* old browser */ } var p = pt(e); o.drag(p[0], p[1], 'down', api); host.classList.add('touched'); kick(); });
    cv.addEventListener('pointermove', function (e) { if (e.pointerId !== at) return; var l = e.getCoalescedEvents ? e.getCoalescedEvents() : [e]; if (!l.length) l = [e];
      l.forEach(function (q) { var p = pt(q); o.drag(p[0], p[1], 'move', api); }); kick(); });
    ['pointerup', 'pointercancel'].forEach(function (n) { cv.addEventListener(n, function (e) { if (e.pointerId !== at) return; at = null; var p = pt(e); o.drag(p[0], p[1], 'up', api); kick(); }); });
    if (W.IntersectionObserver) new IntersectionObserver(function (es) { on = es[es.length - 1].isIntersecting; if (on) kick(); }).observe(host);
    D.addEventListener('visibilitychange', function () { if (!D.hidden) kick(); });
    W.DEMO3D = api;
    o.ready.then(function () { host.appendChild(cv); live = true; size(); if (W.ResizeObserver) new ResizeObserver(function () { if (host.clientWidth !== w || host.clientHeight !== h) size(); }).observe(host);
      requestAnimationFrame(function () { requestAnimationFrame(function () { host.classList.add('gl-on'); host.dataset.three = 'on'; fire('demo3d'); }); }); },
      function () { host.dataset.three = 'fail'; });
    return api;
  };
  var pics = {};
  W.demoPic = function (src) {   // one picture, decoded before it is used
    return pics[src] || (pics[src] = new Promise(function (ok, no) { var i = new Image(); i.onload = function () { (i.decode ? i.decode() : Promise.resolve()).then(function () { ok(i); }, function () { ok(i); }); };
      i.onerror = function () { delete pics[src]; no(new Error('picture')); }; i.src = src; }));
  };
  var y = D.querySelectorAll('[data-year]');
  for (var i = 0; i < y.length; i++) y[i].textContent = String(new Date().getFullYear());
})();

/* opened from his own Agency screen: a way back. A client who opens the demo by its link never sees it. */
(function () {
  var from = '';
  try { from = new URL(document.referrer).pathname; } catch (e) { return; }
  if (!/\/renaissance\/agency\.html$/.test(from) || !document.body) return;
  var a = document.createElement('a');
  a.href = '../../../renaissance/agency.html'; a.textContent = '\u2039 Agency'; a.setAttribute('aria-label', 'Back to Agency');
  a.style.cssText = 'display:flex;align-items:center;min-height:44px;padding:env(safe-area-inset-top,0px) 20px 0;font:600 16px/1 system-ui,sans-serif;color:#fff;background:#0b0b10;text-decoration:none;position:relative;z-index:5';
  a.addEventListener('click', function (e) { if (history.length > 1) { e.preventDefault(); history.back(); } });
  document.body.insertBefore(a, document.body.firstChild);
})();
