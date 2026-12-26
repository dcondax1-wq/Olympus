/* HS KIT, the hero's player (docs/HOME_WAVE_1225.md; styles in hs.css). Classic script, never throws.
 *   HS.view(el, { still, loop, draw, video })   fills .hs-view: `still` (webp/jpg, the first thing seen), then a seamless `loop` (mp4,
 *      muted, starts on its own; a phone that refuses video keeps the still) and / or draw(ctx, w, h, t, dt) on a canvas at the phone's
 *      sharpness (3x at most) for the page's own live data. Everything holds still under an intro film (html.oly-intro-on), off screen,
 *      in the background and with Reduce Motion (draw() then runs once per data change: call the returned .redraw()).
 *   HS.once(name, fn)   an entrance that runs one time per app open (once.js); returns true when it ran.
 *   HS.count(el, to, fmt)   a number rolling up once (HS.once inside), else set at once. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement;
  if (W.HS) return;
  var calm = false; try { calm = W.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
  function held() { return D.hidden || H.classList.contains('oly-intro-on') || H.classList.contains('forge-on'); }
  function view(el, o) {
    if (!el) return { redraw: function () {} };
    o = o || {};
    var seen = true, v = null, c = null, x = null, w = 0, h = 0, raf = 0, last = 0, t = 0;
    if (o.still) { var im = new Image(); im.alt = ''; im.decoding = 'async'; im.src = o.still; el.appendChild(im); }
    if (o.loop && !calm) {
      v = D.createElement('video'); v.muted = true; v.loop = true; v.playsInline = true; v.preload = 'auto'; v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
      v.setAttribute('aria-hidden', 'true'); v.tabIndex = -1; v.style.opacity = '0'; v.style.transition = 'opacity .4s linear';
      v.addEventListener('playing', function () { v.style.opacity = '1'; }); v.addEventListener('error', function () { try { v.remove(); } catch (e) { /* */ } v = null; });
      el.appendChild(v);
      /* the film is 1 to 3 MB: it starts loading once the page itself is in (2.5 s at the latest), so the page's own files never queue
         behind it; the still shows until then, as before. A data saver keeps the still. */
      if (!(W.navigator.connection && W.navigator.connection.saveData)) {
        var film = function () { if (!v || v.src) return; v.src = o.loop; go(); };
        if (D.readyState === 'complete') film(); else { W.addEventListener('load', film, { once: true }); setTimeout(film, 2500); }
      }
    }
    if (o.draw) { c = D.createElement('canvas'); c.setAttribute('aria-hidden', 'true'); el.appendChild(c); x = c.getContext('2d'); }
    function size() {
      if (!c) return; var r = el.getBoundingClientRect(), d = Math.min(3, W.devicePixelRatio || 1);
      w = r.width; h = r.height; c.width = Math.round(w * d); c.height = Math.round(h * d); x.setTransform(d, 0, 0, d, 0, 0);
    }
    function paint(dt) { if (!c || !w) return; x.clearRect(0, 0, w, h); try { o.draw(x, w, h, t, dt); } catch (e) { /* the still stays */ } }
    function step(n) { raf = 0; var dt = Math.min(.05, (n - last) / 1000 || 0); last = n; t += dt; paint(dt); go(); }
    function go() {
      var on = seen && !held();
      if (v && v.src) { if (on && v.paused) { var p; try { p = v.play(); } catch (e) { /* */ } if (p && p.catch) p.catch(function () { /* the still stays */ }); } else if (!on && !v.paused) v.pause(); }
      if (c && !calm && on && !raf) raf = W.requestAnimationFrame(step);
    }
    size(); paint(0); go();
    try { new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; go(); }).observe(el); } catch (e) { /* */ }
    try { new ResizeObserver(function () { size(); paint(0); }).observe(el); } catch (e) { /* */ }
    try { new MutationObserver(go).observe(H, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* */ }
    D.addEventListener('visibilitychange', go); W.addEventListener('pageshow', go);
    return { redraw: function () { paint(0); }, video: v, canvas: c };
  }
  function once(name, fn) { var O = W.OlyOnce; if (calm || (O && !O.first('hs:' + name))) return false; fn(); return true; }
  function count(el, to, fmt) {
    if (!el) return; fmt = fmt || String;
    if (typeof to !== 'number' || !isFinite(to)) { el.textContent = to == null ? '' : to; return; }
    if (!once('count:' + location.pathname + ':' + (el.id || el.className), function () {
      var t0 = 0, D0 = 700; el.textContent = fmt(0);
      (function f(n) { if (held()) { t0 = 0; W.requestAnimationFrame(f); return; } if (!t0) t0 = n || 1; var k = Math.min(1, ((n || 1) - t0) / D0); el.textContent = fmt(to * (1 - Math.pow(1 - k, 3))); if (k < 1) W.requestAnimationFrame(f); else el.textContent = fmt(to); })(0);
    })) el.textContent = fmt(to);
  }
  W.HS = { view: view, once: once, count: count, calm: calm, held: held };
})();
