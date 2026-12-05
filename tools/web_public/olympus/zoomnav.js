/* ZOOMNAV (fx10 lane 1). iOS-style zoom navigation.
   Card[data-zoom] -> full-screen sheet from its exact rect (spring), page behind recedes, close = X / swipe down / Esc / back button.
   Overview: pinch in (two fingers) or the floating button -> every [data-zoom-section] floats in a 3D wall; tap one to zoom back into it.
   API: OlyZoom.open(el, contentNodeOrHTML?)  OlyZoom.close()  OlyZoom.overview()  OlyZoom.onOpen = function (card) { return node|html }
   Detail content order: explicit arg > OlyZoom.onOpen(card) > <template data-zoom-detail> (inside the card or next sibling) > clone of the card.
   Root that recedes: [data-zoom-root], else <main>, else <body>. No data invented: content is whatever the page gives. */
(function () {
  'use strict';
  if (window.OlyZoom) return;
  var D = document, H = D.documentElement, st = { sheet: null, card: null, over: null, busy: false, pushed: false };
  function calm() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) {}
    try { var q = localStorage.getItem('jfx') || localStorage.getItem('oly.fx'); if (q === 'off') return true; } catch (e) {}
    return false;
  }
  var spring = (function () { // damped spring sampled into a CSS linear() easing (falls back to an overshoot bezier)
    var ok = false; try { ok = window.CSS && CSS.supports('transition-timing-function', 'linear(0, 1)'); } catch (e) {}
    if (!ok) return 'cubic-bezier(.2, 1.15, .3, 1)';
    var pts = [], k = 0.0, n = 28, w = 11, z = 0.62;
    for (var i = 0; i <= n; i++) { var t = i / n * 1.1; var v = 1 - Math.exp(-z * w * t) * (Math.cos(w * Math.sqrt(1 - z * z) * t) + z / Math.sqrt(1 - z * z) * Math.sin(w * Math.sqrt(1 - z * z) * t)); pts.push(+v.toFixed(3)); }
    pts[pts.length - 1] = 1; return 'linear(' + pts.join(', ') + ')';
  })();
  function root() { return D.querySelector('[data-zoom-root]') || D.querySelector('main') || D.body; }
  function el(tag, cls, html) { var e = D.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function vw() { return H.clientWidth || innerWidth; }
  function vh() { return innerHeight; }
  function applyCalm() { H.classList.toggle('zn-calm', calm()); }
  function ensure() {
    if (st.scrim) return;
    applyCalm(); root().classList.add('zn-root');
    st.scrim = el('div', 'zn-scrim'); D.body.appendChild(st.scrim);
  }
  function titleOf(card) {
    return card.getAttribute('data-zoom-title') || card.getAttribute('aria-label') || (card.querySelector('h1,h2,h3,h4,[data-title]') || {}).textContent || 'Details';
  }
  function content(card, given) {
    var c = given;
    if (c == null && typeof OlyZoom.onOpen === 'function') { try { c = OlyZoom.onOpen(card); } catch (e) { c = null; } }
    if (c == null) {
      var t = card.querySelector('template[data-zoom-detail]');
      if (!t) { var s = card.nextElementSibling; if (s && s.matches && s.matches('template[data-zoom-detail]')) t = s; }
      if (!t && card.getAttribute('data-zoom') && card.getAttribute('data-zoom').charAt(0) === '#') t = D.querySelector(card.getAttribute('data-zoom'));
      if (t) c = t.content ? t.content.cloneNode(true) : el('div', '', t.innerHTML);
    }
    if (c == null) { var k = card.cloneNode(true); k.removeAttribute('data-zoom'); k.removeAttribute('id'); k.style.cssText = ''; c = k; }
    var frag = D.createDocumentFragment();
    if (typeof c === 'string') { var w = el('div', '', c); while (w.firstChild) frag.appendChild(w.firstChild); }
    else frag.appendChild(c);
    return frag;
  }
  function easeOpts(ms, easing) { return { duration: calm() ? 1 : ms, easing: calm() ? 'linear' : easing, fill: 'both' }; }
  function anim(node, frames, o) { try { return node.animate(frames, o); } catch (e) { return { finished: Promise.resolve(), cancel: function () {} }; } }
  function done(a) { return a && a.finished ? a.finished.catch(function () {}) : Promise.resolve(); }
  function flipFrom(r) {
    var sx = Math.max(r.width / vw(), .02), sy = Math.max(r.height / vh(), .02);
    return 'translate(' + r.left + 'px,' + r.top + 'px) scale(' + sx + ',' + sy + ')';
  }

  function open(card, given) {
    if (!card || st.sheet || st.busy) return;
    ensure(); st.busy = true; st.card = card;
    var r = card.getBoundingClientRect(), sheet = el('div', 'zn-sheet'), head = el('div', 'zn-head'), body = el('div', 'zn-body');
    sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-modal', 'true');
    var title = titleOf(card).replace(/\s+/g, ' ').trim().slice(0, 60);
    head.appendChild(el('span', 'zn-grab'));
    head.appendChild(el('h2', 'zn-title', '')).textContent = title;
    var x = el('button', 'zn-x', '&#10005;'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); head.appendChild(x);
    body.appendChild(content(card, given));
    Array.prototype.forEach.call(body.children, function (c, i) { c.classList.add('zn-rise'); c.style.setProperty('--zn-i', Math.min(i, 8)); });
    sheet.appendChild(head); sheet.appendChild(body); D.body.appendChild(sheet); st.sheet = sheet; st.body = body;
    H.classList.add('zn-sheet-on'); card.classList.add('zn-hide');
    try { history.pushState({ olyzoom: 1 }, ''); st.pushed = true; } catch (e) { st.pushed = false; }
    var rad = Math.min(24, parseFloat(getComputedStyle(card).borderTopLeftRadius) || 20);
    var a = anim(sheet, [{ transform: flipFrom(r), borderRadius: (rad / Math.max(r.width / vw(), .02)) + 'px', opacity: .9 }, { transform: 'translate(0,0) scale(1,1)', borderRadius: '0px', opacity: 1 }], easeOpts(700, spring));
    anim(body, [{ opacity: 0 }, { opacity: 1 }], { duration: calm() ? 1 : 320, delay: calm() ? 0 : 160, fill: 'both' });
    done(a).then(function () { st.busy = false; try { a.cancel && a.commitStyles && 0; } catch (e) {} x.focus({ preventScroll: true }); });
    x.addEventListener('click', function () { close(); });
    drag(sheet, body);
    var fx = calm() ? 0 : 1;
    if (fx) try { D.dispatchEvent(new CustomEvent('olyzoom:open', { detail: { card: card } })); } catch (e) {}
  }

  function close(fromPop, dragFrom) {
    var sheet = st.sheet, card = st.card; if (!sheet || st.closing) return;
    st.closing = true;
    if (st.pushed && !fromPop) { st.pushed = false; st.skipPop = true; try { history.back(); } catch (e) {} } else st.pushed = false;
    H.classList.remove('zn-sheet-on');
    var r = card && card.isConnected ? card.getBoundingClientRect() : null;
    var vis = r && r.bottom > 0 && r.top < vh();
    var from = dragFrom || 'translate(0,0) scale(1,1)';
    var to = vis ? flipFrom(r) : 'translate(0px,' + vh() + 'px) scale(.9,.9)';
    anim(st.body, [{ opacity: 1 }, { opacity: 0 }], { duration: calm() ? 1 : 140, fill: 'both' });
    var a = anim(sheet, [{ transform: from, borderRadius: '0px', opacity: 1 }, { transform: to, borderRadius: vis ? '24px' : '0px', opacity: vis ? .9 : 0 }], easeOpts(520, 'cubic-bezier(.3, .9, .25, 1)'));
    done(a).then(function () {
      if (card) card.classList.remove('zn-hide');
      sheet.remove(); st.sheet = null; st.card = null; st.closing = false; st.busy = false;
      try { if (card && card.focus) card.focus({ preventScroll: true }); } catch (e) {}
    });
  }

  function drag(sheet, body) { // swipe down from the top of the sheet: it follows the finger, shrinks, then closes or springs back
    var y0 = 0, x0 = 0, dy = 0, on = false, t0 = 0;
    sheet.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 1 || st.closing) return;
      on = body.scrollTop <= 0; y0 = e.touches[0].clientY; x0 = e.touches[0].clientX; dy = 0; t0 = Date.now();
    }, { passive: true });
    sheet.addEventListener('touchmove', function (e) {
      if (!on || e.touches.length !== 1) return;
      var d = e.touches[0].clientY - y0; if (d < 6 && dy === 0) return;
      if (Math.abs(e.touches[0].clientX - x0) > Math.abs(d) * 1.2 && dy === 0) { on = false; return; }
      dy = Math.max(0, d); var s = 1 - Math.min(dy / 900, .22);
      sheet.style.transition = 'none'; sheet.style.transformOrigin = '50% 0';
      sheet.style.transform = 'translate(0,' + dy * .8 + 'px) scale(' + s + ')'; sheet.style.borderRadius = Math.min(dy / 6, 28) + 'px';
      if (e.cancelable) e.preventDefault();
    }, { passive: false });
    sheet.addEventListener('touchend', function () {
      if (!on || dy === 0) { on = false; return; }
      var fast = dy / Math.max(Date.now() - t0, 1) > .5, far = dy > 130; on = false;
      var cur = sheet.style.transform, s = 1 - Math.min(dy / 900, .22);
      sheet.style.transform = ''; sheet.style.borderRadius = ''; sheet.style.transformOrigin = '0 0'; sheet.style.transition = '';
      if (far || fast) close(false, 'translate(0,' + dy * .8 + 'px) scale(' + s + ')');
      else { anim(sheet, [{ transform: cur.replace(/translate\(0,/, 'translate(0,').replace('scale(', 'scale('), transformOrigin: '50% 0' }, { transform: 'translate(0,0) scale(1)', transformOrigin: '0 0' }], easeOpts(500, spring)); sheet.style.transformOrigin = '0 0'; }
      dy = 0;
    }, { passive: true });
  }

  /* ---------- overview wall ---------- */
  function sections() {
    var r = root(), l = r.querySelectorAll('[data-zoom-section]');
    if (!l.length) l = r.querySelectorAll(':scope > section, :scope > .tdk, :scope > article');
    return Array.prototype.filter.call(l, function (s) { return s.offsetHeight > 40; });
  }
  function secTitle(s, i) {
    return s.getAttribute('data-zoom-section') || s.getAttribute('data-zoom-title') || (s.querySelector('h1,h2,h3,.tdk-k') || {}).textContent || ('Section ' + (i + 1));
  }
  function nearestIndex(list) {
    var best = 0, bd = 1e9, mid = vh() * .35;
    list.forEach(function (s, i) { var r = s.getBoundingClientRect(), d = Math.abs(r.top + Math.min(r.height, vh()) / 2 - mid); if (r.bottom > 0 && d < bd) { bd = d; best = i; } });
    return best;
  }
  function overview() {
    if (st.over || st.sheet) return;
    var list = sections(); if (!list.length) return;
    ensure();
    var over = el('div', 'zn-over'), wall = el('div', 'zn-wall'), tiles = [], cur = nearestIndex(list), sc = cur, W = root().clientWidth || vw();
    over.setAttribute('role', 'dialog'); over.setAttribute('aria-label', 'Overview');
    over.appendChild(el('div', 'zn-otitle', 'Overview'));
    var dn = el('button', 'zn-odone', 'Done'); dn.type = 'button'; over.appendChild(dn);
    list.forEach(function (s, i) {
      var t = el('div', 'zn-tile'), k = s.cloneNode(true), q = 300 / W;
      Array.prototype.forEach.call(k.querySelectorAll('[id]'), function (n) { n.removeAttribute('id'); });
      Array.prototype.forEach.call(k.querySelectorAll('script,canvas'), function (n) { n.remove(); });
      k.removeAttribute('id'); k.classList.remove('zn-hide'); k.classList.add('zn-clone'); k.style.cssText += ';width:' + W + 'px;margin:0;transform:scale(' + q + ');pointer-events:none';
      k.setAttribute('aria-hidden', 'true'); t.appendChild(k);
      t.appendChild(el('div', 'zn-tlabel')).textContent = secTitle(s, i).replace(/\s+/g, ' ').trim().slice(0, 40);
      t.setAttribute('role', 'button'); t.tabIndex = 0; t.setAttribute('aria-label', 'Go to ' + t.textContent);
      wall.appendChild(t); tiles.push(t);
    });
    over.appendChild(wall); D.body.appendChild(over); st.over = over;
    var SP = 214;
    function lay(s, ent) {
      tiles.forEach(function (t, i) {
        var d = i - s, a = Math.abs(d);
        var tr = calm() ? 'translate3d(0,' + d * SP + 'px,0)' : 'translate3d(' + (-d * 6) + 'px,' + d * SP + 'px,' + (-a * 150) + 'px) rotateY(-12deg) rotateX(' + (-d * 5) + 'deg)';
        if (ent) tr = calm() ? tr : 'translate3d(0,' + (d * 40) + 'px,-1800px) rotateX(40deg)';
        t.style.transform = tr; t.style.opacity = ent ? 0 : Math.max(0, 1 - a * .28);
        t.style.zIndex = 50 - Math.round(a * 4); t.dataset.cur = a < .5 ? '1' : '0';
      });
    }
    lay(sc, true); wall.classList.add('zn-enter'); H.classList.add('zn-over-on');
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      tiles.forEach(function (t, i) { t.style.transitionDelay = calm() ? '0s' : (i * 45) + 'ms'; }); lay(sc, false);
      setTimeout(function () { wall.classList.remove('zn-enter'); tiles.forEach(function (t) { t.style.transitionDelay = ''; }); }, 1100 + tiles.length * 45);
    }); });
    try { history.pushState({ olyzoom: 2 }, ''); st.pushed2 = true; } catch (e) { st.pushed2 = false; }

    var y0 = 0, s0 = 0, moved = 0, last = 0, lt = 0, vel = 0, raf = 0, down = false, pdist = 0;
    function clamp(v) { return Math.max(-0.35, Math.min(list.length - 1 + .35, v)); }
    function loop() {
      if (!st.over) return; sc = clamp(sc + vel); vel *= .93;
      var tgt = Math.round(sc);
      if (!down) { vel += (tgt - sc) * .035; }
      lay(sc, false);
      if (!down && Math.abs(vel) < .0008 && Math.abs(tgt - sc) < .002) { sc = tgt; lay(sc, false); raf = 0; return; }
      raf = requestAnimationFrame(loop);
    }
    over.addEventListener('pointerdown', function (e) { down = true; y0 = e.clientY; s0 = sc; moved = 0; last = e.clientY; lt = performance.now(); vel = 0; if (!raf) raf = requestAnimationFrame(loop); });
    over.addEventListener('pointermove', function (e) {
      if (!down) return; moved = Math.max(moved, Math.abs(e.clientY - y0)); var now = performance.now();
      sc = clamp(s0 - (e.clientY - y0) / SP);
      vel = -(e.clientY - last) / SP * (16 / Math.max(now - lt, 1)) * .5; last = e.clientY; lt = now;
    });
    over.addEventListener('pointerup', function (e) {
      down = false; if (moved < 10) { var t = e.target.closest ? e.target.closest('.zn-tile') : null; if (t) pick(tiles.indexOf(t)); }
    });
    over.addEventListener('pointercancel', function () { down = false; });
    over.addEventListener('wheel', function (e) { vel += e.deltaY / SP * .08; if (!raf) raf = requestAnimationFrame(loop); }, { passive: true });
    over.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { var t = e.target.closest('.zn-tile'); if (t) { e.preventDefault(); pick(tiles.indexOf(t)); } } });
    over.addEventListener('touchstart', function (e) { if (e.touches.length === 2) pdist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY); }, { passive: true });
    over.addEventListener('touchmove', function (e) { if (e.touches.length === 2 && pdist) { var d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY); if (d / pdist > 1.35) { pdist = 0; pick(Math.round(sc)); } } }, { passive: true });
    dn.addEventListener('click', function () { pick(cur); });
    st.overClose = function (fromPop) {
      var o = st.over; if (!o) return; st.over = null; cancelAnimationFrame(raf);
      if (st.pushed2 && !fromPop) { st.pushed2 = false; st.skipPop = true; try { history.back(); } catch (e) {} } else st.pushed2 = false;
    };
    function pick(i) {
      i = Math.max(0, Math.min(list.length - 1, i)); var s = list[i];
      var o = st.over; if (!o) return; st.overClose();
      var top = s.getBoundingClientRect().top + (window.pageYOffset || 0);
      try { window.scrollTo(0, Math.max(0, top - 60)); } catch (e) {}
      H.classList.remove('zn-over-on');
      var tl = tiles[i]; if (tl && !calm()) { tl.style.transition = 'transform .5s cubic-bezier(.3,.9,.25,1)'; tl.style.transform = 'translate3d(0,0,500px)'; }
      anim(o, [{ opacity: 1, transform: 'scale(1)' }, { opacity: 0, transform: calm() ? 'none' : 'scale(1.5)' }], { duration: calm() ? 1 : 460, easing: 'cubic-bezier(.3,.9,.25,1)', fill: 'both' });
      setTimeout(function () { o.remove(); }, calm() ? 20 : 480);
    }
    st.pick = pick;
  }

  /* ---------- wiring ---------- */
  function cardOf(t) { return t && t.closest ? t.closest('[data-zoom]') : null; }
  D.addEventListener('click', function (e) {
    var c = cardOf(e.target); if (!c || st.sheet || st.over) return;
    var inner = e.target.closest('a[href],button,input,select,textarea,label');
    if (inner && c.contains(inner) && inner !== c && !inner.hasAttribute('data-zoom-pass')) return;
    open(c);
  });
  D.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { if (st.sheet) close(); else if (st.over) st.pick(nearestIndex(sections())); return; }
    if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('[data-zoom]') && !st.sheet) { e.preventDefault(); open(e.target); }
  });
  addEventListener('popstate', function () {
    if (st.skipPop) { st.skipPop = false; return; }
    if (st.sheet) { st.pushed = false; close(true); } else if (st.over) { st.pushed2 = false; st.pick(nearestIndex(sections())); }
  });
  var pd = 0;
  D.addEventListener('touchstart', function (e) { var t = e.target; pd = e.touches.length === 2 && !(t && t.closest && t.closest('canvas,svg,[data-chartzoom],[data-hero3d],[data-acct3d],[data-zoom-nopinch]')) ? Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY) : 0; }, { passive: true });
  D.addEventListener('touchmove', function (e) {
    if (pd && e.touches.length === 2 && !st.sheet && !st.over) { var d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY); if (d / pd < .72) { pd = 0; overview(); } }
  }, { passive: true });
  function fab() {
    if (D.querySelector('.zn-fab') || (root().hasAttribute && root().hasAttribute('data-zoom-nofab'))) return;
    var b = el('button', 'zn-fab', '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>');
    b.type = 'button'; b.setAttribute('aria-label', 'Overview of all sections'); b.addEventListener('click', overview); D.body.appendChild(b);
  }
  function init() {
    applyCalm(); ensure(); fab();
    Array.prototype.forEach.call(D.querySelectorAll('[data-zoom]'), function (c) { if (!c.hasAttribute('tabindex') && !c.matches('a,button')) { c.tabIndex = 0; c.setAttribute('role', 'button'); } });
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', init); else init();
  window.OlyZoom = { open: open, close: function () { close(); }, overview: overview, onOpen: null, isOpen: function () { return !!(st.sheet || st.over); } };
})();
