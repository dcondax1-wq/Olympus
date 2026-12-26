/* The agency website (lane a-site, 2026-12-26). Every page reads fine without this file; it adds the light / dark button, the street,
   the demo viewer, the price maths and the contact form. The form only opens the visitor's own mail or text app: nothing is sent or
   stored by the site. Kept on the device: the light / dark choice, and (for this visit) that the opening has played. */
(function () {
  'use strict';
  var d = document, w = window, root = d.documentElement;
  var $ = function (s, e) { return (e || d).querySelector(s); }, $$ = function (s, e) { return [].slice.call((e || d).querySelectorAll(s)); };
  var usd = function (v) { return '$' + Math.round(v).toLocaleString('en-US'); };
  var st = w.__site = { street: 'none', form: '', brand: false };
  var B = {}; try { B = JSON.parse($('#brand').textContent); } catch (e) { /* the page's own words stay */ }
  var reduce = false; try { reduce = w.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }

  /* light / dark: one choice, remembered (the head script has already set it) */
  function theme(t) { root.setAttribute('data-theme', t); root.setAttribute('data-scheme', t); try { localStorage.setItem('ren.theme', t); } catch (e) { /* private mode: this page still switches */ } label(); if (street) street.day(t === 'light'); }
  function label() { var dark = root.getAttribute('data-theme') === 'dark', b = $('#theme'), m = $('meta[name=theme-color]'); if (b) b.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode'); if (m) m.content = dark ? '#0a0e17' : '#f4f6fa'; }
  label();
  if ($('#theme')) $('#theme').addEventListener('click', function () { theme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); });
  var bar = $('.bar'), scr = function () { bar.classList.toggle('on', w.scrollY > 8); }; w.addEventListener('scroll', scr, { passive: true }); scr();
  var mb = $('#menu'), nav = $('.bar nav');
  function menu(o) { nav.classList.toggle('open', o); mb.setAttribute('aria-expanded', String(o)); }
  mb.addEventListener('click', function () { menu(!nav.classList.contains('open')); });
  nav.addEventListener('click', function (e) { if (e.target.closest('a')) menu(false); });
  d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && nav.classList.contains('open')) { menu(false); mb.focus(); } });

  /* the name, phone and email come from one file (brand.json); the page was built with it, this picks up a later change */
  function realPhone(p) { return /\d{7}/.test(String(p || '').replace(/\D/g, '')) && !/555-?01\d\d/.test(p); }
  function realMail(m) { return /^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(m || '') && !/@example\.|yourdomain/i.test(m); }
  function tel(p) { var n = String(p).replace(/\D/g, ''); return '+' + (n.length === 10 ? '1' + n : n); }
  function brand(b) {
    B.phone = realPhone(b.phone) ? b.phone : ''; B.sms = realPhone(b.sms) ? b.sms : B.phone; B.email = realMail(b.email) ? b.email : '';
    if (b.name) { $$('[data-b=name]').forEach(function (e) { e.textContent = b.name; }); if (B.name) d.title = d.title.split(B.name).join(b.name); B.name = b.name; }
    $$('[data-b=phone]').forEach(function (e) { e.hidden = !B.phone; if (B.phone) { e.href = 'tel:' + tel(B.phone); e.textContent = (e.getAttribute('data-pre') || '') + B.phone; } });
    $$('[data-b=email]').forEach(function (e) { e.hidden = !B.email; if (B.email) { e.href = 'mailto:' + B.email; e.textContent = B.email; } });
    $$('[data-b=waiting]').forEach(function (e) { e.hidden = !!(B.phone || B.email); });
    $$('[data-via=email]').forEach(function (e) { e.hidden = !B.email; }); $$('[data-via=sms]').forEach(function (e) { e.hidden = !B.sms; });
    var copy = $('[data-via=copy]'); if (copy) copy.classList.toggle('quiet', !!B.email); st.brand = true;
  }
  brand({ name: B.name, phone: B.phone, sms: B.sms, email: B.email });
  if (B.src) fetch(B.src, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) brand(j); }).catch(function () { /* keep what the page has */ });

  /* the street */
  var street = null, hero = $('.hero'), sign = $('#sign'), typed = '';
  function toContact(name) { return 'contact.html' + (name ? '#b=' + encodeURIComponent(name) : ''); }
  function shopName(v) { typed = v; $$('[data-shop]').forEach(function (e) { e.textContent = v || e.getAttribute('data-shop'); }); $$('a[data-start]').forEach(function (a) { a.href = a.getAttribute('href').replace(/#.*/, '') + (v ? '#b=' + encodeURIComponent(v) + (a.getAttribute('data-more') || '') : ''); }); }
  var hb = /[#&]b=([^&]*)/.exec(location.hash); if (hb && hero) try { shopName(decodeURIComponent(hb[1].replace(/\+/g, ' ')).trim().slice(0, 34)); } catch (e) { /* a broken link: the plain page */ }
  function flat(why) { st.street = 'flat'; st.why = why; hero.classList.add('flat'); }
  function openStreet() {
    var cv = $('canvas', hero), played = false; try { played = sessionStorage.getItem('ag.film') === '1'; } catch (e) { /* */ }
    var c = navigator.connection; if (c && c.saveData) return flat('data saver');
    st.street = 'loading';
    Promise.all([import(cv.getAttribute('data-src')), d.fonts && d.fonts.load ? d.fonts.load('750 40px Bricolage').catch(function () {}) : 0]).then(function (r) {
      street = r[0].mount(cv, { name: typed, day: root.getAttribute('data-theme') !== 'dark', still: reduce, played: played, top: function () { var x = $('.words', hero); return x.offsetTop + x.offsetHeight; }, onState: function () { st.street = 'open'; } });
      if (w.ResizeObserver) new ResizeObserver(function () { street.fit(); }).observe($('.words', hero));   // the words grew: the street makes room
      st.street = reduce || played ? 'open' : 'film'; w.__street = street; cv.classList.add('up'); try { sessionStorage.setItem('ag.film', '1'); } catch (e) { /* */ }
    }).catch(function (e) { flat(String(e && e.message || e)); });
  }
  if (hero) {
    if (d.readyState === 'complete') openStreet(); else w.addEventListener('load', openStreet);
    if (sign) wireSign();
  }
  function wireSign() {
    var inp = $('input', sign), out = $('output', sign), wait = 0;
    if (typed) inp.value = typed;
    inp.addEventListener('input', function () { clearTimeout(wait); wait = setTimeout(function () { shopName(inp.value.trim()); if (street) street.name(typed); }, 60); });
    sign.addEventListener('submit', function (e) {
      e.preventDefault(); clearTimeout(wait); var v = inp.value.trim(); if (!v) { out.textContent = 'Type your business name first.'; inp.focus(); return; }
      shopName(v); if (street) street.name(v, true); inp.blur();
      out.textContent = 'That one is yours. '; var a = d.createElement('a'); a.href = toContact(v); a.textContent = 'Ask for your free sample'; out.appendChild(a);
    });
  }

  /* same shop, two first looks */
  var look = $('.look');
  if (look) $$('.seg button', look).forEach(function (b) { b.addEventListener('click', function () { look.setAttribute('data-lights', b.value); $$('.seg button', look).forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); }); });

  /* a demo opens in a phone on a big screen; on a phone it simply opens */
  var box = $('dialog.try');
  if (box && box.showModal) {
    d.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a.demo'); if (!a || !a.getAttribute('href') || w.innerWidth < 900 || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); $('iframe', box).src = a.href; $('iframe', box).title = $('b', a).textContent + ' sample site'; $('h2', box).textContent = $('b', a).textContent; $('p', box).textContent = $('.what', a).textContent; $('a', box).href = a.href; box.showModal();
    });
    box.addEventListener('close', function () { $('iframe', box).src = 'about:blank'; });
    box.addEventListener('click', function (e) { if (e.target === box || e.target.closest('[data-close]') || e.target.classList.contains('in')) box.close(); });
  }
  $$('[data-rail]').forEach(function (b) { b.addEventListener('click', function () { var r = $('.rail'); r.scrollBy({ left: +b.getAttribute('data-rail') * Math.min(r.clientWidth * 0.8, 810), behavior: reduce ? 'auto' : 'smooth' }); }); });

  /* what it costs, in jobs: the bill divided by what one job leaves you. Plain arithmetic, never a promise */
  var calc = $('.calc');
  if (calc) {
    var rng = $('input[type=range]', calc), plan = $('select', calc), big = $('.big', calc), say = $('.ans p', calc);
    var run = function () {
      var o = plan.selectedOptions[0], year = +o.getAttribute('data-year'), v = +rng.value; rng.style.setProperty('--at', (v - rng.min) / (rng.max - rng.min) * 100 + '%');
      $('output', calc).textContent = String(v); big.textContent = usd(Math.ceil(year / v)); say.textContent = (v === 1 ? 'is what that job has' : 'is what each of those jobs has') + ' to leave you, after your own costs, to cover ' + o.getAttribute('data-name') + ' (' + usd(year) + ' first year, all in). Simple division, not a promise of new work.';
    };
    rng.addEventListener('input', run); plan.addEventListener('change', run); run();
  }

  /* the contact form writes a message; the visitor's own app sends it */
  var f = $('form.ask:not(#make)');
  if (f) {
    var val = function (n) { var x = f.elements[n]; return x ? String(x.value || '').trim().slice(0, 900) : ''; }, pre = $('pre.msg'), err = $('.err', f);
    var q = {}; (location.hash.slice(1) + '&' + location.search.slice(1)).split('&').forEach(function (p) { var i = p.indexOf('='); if (i > 0) try { q[p.slice(0, i)] = decodeURIComponent(p.slice(i + 1).replace(/\+/g, ' ')); } catch (e) { /* */ } });
    if (q.b) f.elements.name.value = q.b.slice(0, 80); if (q.town) f.elements.town.value = q.town.slice(0, 60);
    if (q.plan && $('option[value="' + q.plan.replace(/[^a-z0-9_]/gi, '') + '"]', f.elements.package)) f.elements.package.value = q.plan; if (q.trade) f.elements.trade.value = q.trade.slice(0, 60);
    var text = function () {
      var goals = $$('input[name=goals]:checked', f).map(function (x) { return x.value; }).join(', '), pk = f.elements.package.selectedOptions[0];
      return ['Hello, I would like a sample site.', '', 'Business: ' + (val('name') || '(your business)'), val('trade') && 'Trade: ' + val('trade'), val('town') && 'Town: ' + val('town'), 'Contact: ' + (val('contact') || '(your name)'), val('phone') && 'Phone: ' + val('phone'), goals && 'Goals: ' + goals, 'Plan: ' + pk.textContent, val('code') && 'Card code: ' + val('code'), val('msg') && '\n' + val('msg')].filter(function (x) { return x !== '' || x === 0; }).filter(Boolean).join('\n').replace('site.\n', 'site.\n\n');
    };
    var paint = function () { pre.textContent = text(); }; f.addEventListener('input', paint); f.addEventListener('change', paint); paint();
    var via = 'copy'; f.addEventListener('click', function (e) { var b = e.target.closest('button[data-via]'); if (b) via = b.getAttribute('data-via'); });
    f.addEventListener('submit', function (e) {
      e.preventDefault(); if (e.submitter && e.submitter.getAttribute('data-via')) via = e.submitter.getAttribute('data-via');
      var bad = ['name', 'contact'].filter(function (n) { var no = !val(n); f.elements[n].setAttribute('aria-invalid', String(no)); return no; });
      if (bad.length) { err.textContent = bad[0] === 'name' ? 'Add your business name so we know whose sign to light.' : 'Add your name so we know who to answer.'; f.elements[bad[0]].focus(); return; }
      var ph = val('phone'), few = ph && ph.replace(/\D/g, '').length < 10; f.elements.phone.setAttribute('aria-invalid', String(!!few));
      if (few) { err.textContent = 'That phone number looks short. Add all 10 digits, or leave it empty.'; f.elements.phone.focus(); return; }
      err.textContent = ''; var note = $('#sent'), t = text(), sub = 'Sample site for ' + val('name');
      if (via === 'copy') { var ok = function () { note.textContent = 'Copied. Paste it into any message to us.'; }; st.form = 'copy:' + t; if (navigator.clipboard) navigator.clipboard.writeText(t).then(ok, function () { note.textContent = 'Select the message above and copy it.'; }); else note.textContent = 'Select the message above and copy it.'; return; }
      var href = via === 'sms' ? 'sms:' + tel(B.sms) + (/iP(hone|ad|od)/.test(navigator.userAgent) ? '&' : '?') + 'body=' + encodeURIComponent(t) : 'mailto:' + B.email + '?subject=' + encodeURIComponent(sub) + '&body=' + encodeURIComponent(t);
      st.form = href; note.textContent = via === 'sms' ? 'Your messages app is opening. Press send there.' : 'Your mail app is opening. Press send there.'; if (!w.__noNav) location.href = href;
    });
  }
})();
