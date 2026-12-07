/* JARVIS HOME MOTION (jarvis/home-motion.js + home-motion.css, night-dash3dB 2026-12-07; owner: "tons of stuff 3D ... things spinning, moving").
 * The home cards around the market globe come alive WITHOUT another WebGL context (the court and the globe already hold two on the phone):
 *   - the three first tiles (#hfirst) float in 3D, staggered, and lean toward your finger; a status ring spins round each one in its OWN colour:
 *     mint = ok, gold = heads up, red = needs you (from the tile's tone, which home-cards.js takes from the real feeds), violet = calm
 *   - the cards below (#hcopilot, #htoday, #hfavs: bot cards, day rows, app chips) flip up in 3D as they reach the screen, then lean on touch
 * Classic script, no data of its own, never changes a number or a tap target (taps stay the shell's [data-app] / [data-say]).
 * Off on LITE / 3D Off (OLYMPUS.fx() or localStorage 'jfx' low / off) and on reduced motion: the cards stay exactly as home-cards.js drew them.
 * window.JARVIS_HOME_MOTION = { on(), count() } (tests). Never edits globe*.js or apps.js. */
(function () {
  'use strict';
  var W = window, D = document;
  if (W.JARVIS_HOME_MOTION) return;
  function ls(k) { try { return W.localStorage.getItem(k); } catch (e) { return null; } }
  function mq(q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } }
  function allowed() {
    if (mq('(prefers-reduced-motion: reduce)')) return false;
    var lv = ''; try { lv = W.OLYMPUS && W.OLYMPUS.fx ? W.OLYMPUS.fx() : ''; } catch (e) { lv = ''; }
    lv = lv || ls('jfx') || 'high';
    return lv !== 'low' && lv !== 'off';
  }
  var home = D.getElementById('home'), on = false, n = 0, io = null, mo = null;
  var CARD = '.tile:not(.sk), .hc-bot, .hc-row, .hc-app, #hcopilot > *';
  function css() {
    if (D.getElementById('hmCss')) return;
    var l = D.createElement('link'); l.id = 'hmCss'; l.rel = 'stylesheet';
    var me = D.querySelector('script[src*="home-motion.js"]'); l.href = (me ? me.src.replace(/home-motion\.js.*$/, '') : './') + 'home-motion.css?v=m1';
    D.head.appendChild(l);
  }
  function tone(el) { var c = ' ' + el.className + ' '; return / bad /.test(c) ? 'bad' : / warn /.test(c) ? 'warn' : / ok /.test(c) ? 'ok' : 'calm'; }
  function dress(el, i) {
    if (el.__hm) { el.setAttribute('data-hm-tone', tone(el)); return; }
    el.__hm = 1; n++;
    el.classList.add('hm-card'); el.style.setProperty('--hm-i', String(i % 6));
    if (el.classList.contains('tile')) {
      el.classList.add('hm-tile'); el.setAttribute('data-hm-tone', tone(el));
      var r = D.createElement('span'); r.className = 'hm-ring'; r.setAttribute('aria-hidden', 'true'); el.appendChild(r);
    }
    if (io) io.observe(el); else el.classList.add('hm-in');
    el.addEventListener('pointermove', lean, { passive: true });
    el.addEventListener('pointerleave', rest, { passive: true }); el.addEventListener('pointercancel', rest, { passive: true }); el.addEventListener('pointerup', rest, { passive: true });
  }
  function lean(e) {
    var el = e.currentTarget, r = el.getBoundingClientRect(); if (!r.width) return;
    var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    var ax = -y * 10, ay = x * 12, deg = Math.sqrt(ax * ax + ay * ay);   // lean toward the finger: one axis-angle (the individual 'rotate' property)
    if (deg < 0.2) return;
    el.style.setProperty('--hm-rot', (ax / deg).toFixed(3) + ' ' + (ay / deg).toFixed(3) + ' 0 ' + deg.toFixed(2) + 'deg');
    el.classList.add('hm-lean');
  }
  function rest(e) { var el = e.currentTarget; el.classList.remove('hm-lean'); el.style.removeProperty('--hm-rot'); }
  function scan() {
    if (!on || !home) return;
    var l = home.querySelectorAll(CARD);
    for (var i = 0; i < l.length; i++) dress(l[i], i);
  }
  function start() {
    if (on || !home || !allowed()) return;
    on = true; css(); home.setAttribute('data-hm', 'on');
    io = W.IntersectionObserver ? new IntersectionObserver(function (es) {
      es.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add('hm-in'); io.unobserve(x.target); } });
    }, { rootMargin: '0px 0px -8% 0px' }) : null;
    var t = 0;   // home-cards.js redraws the cards (innerHTML): dress the new ones on the next frame
    mo = new MutationObserver(function () { if (!t) t = (W.requestAnimationFrame || setTimeout)(function () { t = 0; scan(); }); });
    ['hfirst', 'hcopilot', 'htoday', 'hfavs'].forEach(function (id) { var e = D.getElementById(id); if (e) mo.observe(e, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] }); });
    scan();
  }
  function stop() {
    if (!on) return; on = false;
    if (home) home.removeAttribute('data-hm');
    if (mo) mo.disconnect(); if (io) io.disconnect(); mo = io = null;
  }
  W.JARVIS_HOME_MOTION = { on: function () { return on; }, count: function () { return n; } };
  var go = function () { (W.requestIdleCallback || function (f) { setTimeout(f, 200); })(start, { timeout: 1500 }); };
  if (D.readyState === 'complete') go(); else W.addEventListener('load', go, { once: true });
  try { if (W.OLYMPUS && W.OLYMPUS.onFx) W.OLYMPUS.onFx(function () { if (allowed()) start(); else stop(); }); } catch (e) { /* no kit */ }
}());
