/* THE SAMPLES (agency wave 12-26): the picture that moves + holding a sample up to a shop owner. Classic script, for agency/demos/ and the
 * Agency tab. <a class="shot" href="<id>/" data-show="<id>" data-film-phone="..." data-film-wide="..."><img></a>, paths seen from agency/demos/.
 *   - a film loads and plays only while its picture is on the screen (two at most on a phone); Reduce Motion, a data saver: the still stays
 *   - on a phone a tap simply opens the sample: it fills the screen by itself, a swipe back returns
 *   - on a computer a click opens it over the page in real full screen; Esc or "Back" returns. Ctrl / Cmd click opens a tab as always
 * window.SHOW.wire(root) takes in pictures added later. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement, me = D.currentScript, BASE = new URL('.', me ? me.src : location.href).href;
  function mq(q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } }
  var calm = mq('(prefers-reduced-motion: reduce)') || !!(navigator.connection && navigator.connection.saveData);
  function held() { return D.hidden || H.classList.contains('oly-intro-on') || H.classList.contains('shw-on'); }
  var seen = new Map(), io = null;
  function film(a) { return a.getAttribute(mq('(min-width: 700px)') ? 'data-film-wide' : 'data-film-phone') || a.getAttribute('data-film-phone') || a.getAttribute('data-film-wide'); }
  function go() {
    var top = Array.from(seen.keys()).filter(function (a) { return seen.get(a) > .35; }).sort(function (x, y) { return seen.get(y) - seen.get(x); }).slice(0, mq('(min-width: 700px)') ? 4 : 2);
    seen.forEach(function (r, a) {
      var v = a.querySelector('video'), on = !held() && top.indexOf(a) >= 0;
      if (on && !v) {
        v = D.createElement('video'); v.muted = v.loop = v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true'); v.tabIndex = -1;
        v.addEventListener('playing', function () { v.classList.add('on'); });
        v.src = BASE + film(a); a.insertBefore(v, a.querySelector('img, picture').nextSibling);
      }
      if (!v) return;
      if (on && v.paused) { var p = v.play(); if (p && p.catch) p.catch(function () { /* the still stays */ }); } else if (!on && !v.paused) v.pause();
    });
  }
  function wire(root) {
    (root || D).querySelectorAll('.shot[data-show]').forEach(function (a) {
      if (a._shw) return; a._shw = true;
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button || !mq('(hover: hover) and (pointer: fine) and (min-width: 900px)')) return;
        e.preventDefault(); open(a);
      });
      if (calm || !film(a) || !('IntersectionObserver' in W)) return;
      io = io || new IntersectionObserver(function (es) { es.forEach(function (x) { seen.set(x.target, x.intersectionRatio); }); go(); }, { threshold: [0, .2, .36, .6, .85, 1] });
      seen.set(a, 0); io.observe(a);
    });
  }
  function open(a) {
    var box = D.createElement('div'), f = D.createElement('iframe'), b = D.createElement('button'), t = 0, over = false, full = false;
    box.className = 'shw'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', a.getAttribute('aria-label') || 'Sample site');
    f.title = 'Sample site'; f.src = a.href; b.type = 'button'; b.textContent = 'Back';
    box.append(f, b); D.body.append(box); H.classList.add('shw-on'); go();
    function peek() { box.classList.add('peek'); clearTimeout(t); t = setTimeout(function () { box.classList.remove('peek'); }, 2200); }
    function key(e) { if (e.key === 'Escape') close(); }
    function fs() { if (D.fullscreenElement) full = true; else if (full) close(); }
    function close() {
      if (over) return; over = true; clearTimeout(t); D.removeEventListener('keydown', key); D.removeEventListener('fullscreenchange', fs);
      if (D.fullscreenElement && D.exitFullscreen) D.exitFullscreen().catch(function () { /* */ });
      box.remove(); H.classList.remove('shw-on'); a.focus({ preventScroll: true }); go();
    }
    b.addEventListener('click', close); D.addEventListener('keydown', key); D.addEventListener('fullscreenchange', fs); box.addEventListener('mousemove', peek);
    f.addEventListener('load', function () {
      try {
        var w = f.contentWindow;
        if (new URL(w.location.href).pathname === new URL(BASE).pathname) { close(); return; }      // its own "All samples" link leads back here
        w.addEventListener('keydown', key); w.addEventListener('mousemove', peek, { passive: true });
      } catch (e) { /* another host: the button and Esc still work */ }
    });
    if (box.requestFullscreen) box.requestFullscreen().catch(function () { /* the window is enough */ });
    peek(); b.focus({ preventScroll: true });
  }
  D.addEventListener('visibilitychange', go);
  try { new MutationObserver(go).observe(H, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* */ }
  W.SHOW = { wire: wire, base: BASE };
  wire(D);
})();
