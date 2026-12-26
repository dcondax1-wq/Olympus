/* OLYMPUS BTN3D (night-fx3d, owner 2026-12-06: "I want tons of stuff 3D. Every dashboard, every button. Things spinning, moving").
 * The global layer: every button, link-button, chip and card on every page that loads the kit gets 3D, with no page edit.
 * Loaded by olympus/a11y.js (and gate-nav.js on the few pages without it) after the page's load event, on idle:
 *     <script src="../olympus/btn3d.js?v=b4" defer></script>      (a page may also add it itself; it runs once)
 * What it does (one set of delegated listeners on document, nothing per element, no layout reads but one rect per press):
 *   tilt     a press leans the button / card toward the finger in real 3D (perspective), it follows the finger while held,
 *            then springs back (CSS linear() spring). Mouse: a softer lean + a small magnetic pull while hovering.
 *   press    the button sinks in (translateZ under perspective: depth, never a size change)
 *   glare    a light spot under the finger + a gold / violet sweep and a violet glow edge (a temporary child span, removed after)
 *   burst    a small gold / violet particle burst from the tap point (one shared canvas, drawn only while particles live)
 *   ring     primary buttons get a slowly turning conic gold / violet border (@property angle; paused off screen)
 *   spin     a button's icon turns like a coin now and then (ultra / high, <= 10 on screen) and flips once on a tap
 *   ambient  <body data-fx-ambient="nebula"> (WebGL nebula, olympus/ambient3d.js) or ="field" (the 3D particle field, atmos3d.js)
 * Opt out: data-fx="off" (or data-oly-fx-off / data-b3d-off) on the element or any ancestor; <html data-btn3d="off"> for a page.
 * Tiers (the kit's one quality setting, OLYMPUS.fx() / localStorage 'jfx', followed live; ?fx3d=ultra|high|low|off pins it for a test):
 *   ultra / high  everything;  low (LITE, battery saver)  press + glare + a small burst, no idle spins, a still ring
 *   still  (3D Off, prefers-reduced-motion, html data-oly-fx-ui="off")  nothing moves: no tilt, no burst, a still ring, focus rings untouched
 * Auto step-down: frames slower than ~30 ms during a burst, or in a 40-frame probe after load, drop one tier (never stored).
 * Never: preventDefault, a size / position change, a focus-ring override, storage writes, network beyond its own css / ambient files.
 * API window.OLYMPUS_BTN3D = { tier(), stats(), burst(x, y), scan(), stop(), version } (tests/test_btn3d.py). */
(function () {
  'use strict';
  var W = window, d = document, root = d.documentElement;
  if (W.OLYMPUS_BTN3D) return;
  var me = d.currentScript, src = (me && me.src) || '';
  var BASE = src ? src.replace(/[^\/]*$/, '') : '../olympus/';
  var V = (/[?&]v=([\w.-]+)/.exec(src) || [0, 'b1'])[1];
  var LV = ['ultra', 'high', 'low', 'still'];
  var BTN = 'button, [role="button"], [role="tab"], input[type="button"], input[type="submit"], input[type="reset"], summary, ' +
    'a.btn, a[class*="btn"], a[class*="chip"], a[class*="pill"], a[class*="tile"], a[class*="card"], ' +
    '.ag-btn, .ag-iconbtn, .ag-chip, .ag-tab, .chip, .btn';
  var PRIMARY = '.ag-btn.primary, .btn.primary, .btn.gold, .btn-primary, .primary-btn, .big-btn, button.primary, a.primary, [data-fx~="primary"]';
  var ICON = ':scope > svg, :scope > img, :scope > .ag-ic, :scope > .ic, :scope > .icon, :scope > [class*="-icon"], :scope > [data-ag-icon]';
  var OFF = '[data-fx="off"], [data-oly-fx-off], [data-b3d-off]';
  var OWN = '[data-oly-fx], [data-dfx], [data-acct3d], [data-hero3d]';
  var NOKIDS = /^(INPUT|IMG|SELECT|TEXTAREA|VIDEO|CANVAS|IFRAME)$/;
  var CARDRX = /(^|\s)[\w-]*(card|tile)(\s|$)/;
  var COLORS = ['#4baff1', '#7a7d80', '#ced1d4', '#4baff1', '#7a7d80', '#77db89'];
  var S = { presses: 0, bursts: 0, rings: 0, spins: 0, drop: 0, frames: 0, slowFrames: 0, maxFrameMs: 0, probeMs: 0, tier: '' };
  var undo = [], cur = null, hov = null, timers = new WeakMap(), drop = 0, stopped = false;

  function ls(k) { try { return W.localStorage.getItem(k); } catch (e) { return null; } }
  function mq(q) { try { return W.matchMedia(q).matches; } catch (e) { return false; } }
  function reduced() { return mq('(prefers-reduced-motion: reduce)'); }
  function on(t, ev, fn, o) { t.addEventListener(ev, fn, o); undo.push(function () { t.removeEventListener(ev, fn, o); }); }
  function raf(fn) { return (W.requestAnimationFrame || function (f) { return setTimeout(function () { f(Date.now()); }, 16); })(fn); }
  function idle(fn, ms) { if (W.requestIdleCallback) W.requestIdleCallback(fn, { timeout: ms || 1200 }); else setTimeout(fn, 120); }

  // ------------------------------------------------------------------ tier: the kit's quality, reduced motion, the page switches, the step-down
  function baseTier() {
    var m = /[?&]fx3d=(ultra|high|low|off)\b/.exec(W.location.search || '');
    if (m) return m[1] === 'off' ? 'still' : m[1];
    if (root.getAttribute('data-oly-fx-ui') === 'off' || root.getAttribute('data-btn3d') === 'off') return 'still';
    if (d.querySelector('meta[name="olympus-fx-ui"][content="off"]')) return 'still';
    var l = null, O = W.OLYMPUS;
    try { if (O && O.fx) { l = O.fx(); if (l !== 'off' && O.saver && O.saver()) l = 'low'; } } catch (e) { l = null; }
    if (!l) { l = ls('jfx'); if (ls('oly.fx') === 'off') l = 'off'; }
    if (l === 'off') return 'still';
    return LV.indexOf(l) >= 0 ? l : 'high';
  }
  function tier() {
    if (stopped || reduced()) return 'still';
    var t = baseTier(); if (t === 'still') return t;
    return LV[Math.min(2, LV.indexOf(t) + drop)];   // the step-down never goes below low: a press always answers
  }
  function moving() { var t = tier(); return t === 'ultra' || t === 'high'; }
  function apply() {
    var t = tier(); S.tier = t; root.setAttribute('data-b3d', t);
    if (t === 'still') release(cur, false, true);
    spinScan();
  }
  function stepDown(why) {
    if (drop >= 2) return;
    drop++; S.drop = drop; S.why = why; apply();
  }

  // ------------------------------------------------------------------ the stylesheet (in <head> already on most pages via the lead's wiring; else added now)
  if (!d.querySelector('link[href*="btn3d.css"]')) {
    var l = d.createElement('link'); l.rel = 'stylesheet'; l.href = BASE + 'btn3d.css?v=' + V; l.setAttribute('data-b3d-own', '');
    (d.head || root).appendChild(l);
    undo.push(function () { if (l.parentNode) l.parentNode.removeChild(l); });
  }
  // the ring's angle is a registered property where the browser can (Safari 16.4+, Chrome 85+): then it turns; else it stays still
  var PROP = false;
  try { if (W.CSS && CSS.registerProperty) { CSS.registerProperty({ name: '--b3d-a', syntax: '<angle>', inherits: false, initialValue: '0deg' }); PROP = true; } }
  catch (e) { PROP = /already/i.test(String(e && e.message)) || (e && e.name === 'InvalidModificationError'); }

  // ------------------------------------------------------------------ which element a touch is on, and whether it may move
  function optedOut(el) { return !!(el.closest && el.closest(OFF)); }
  function isCard(el) { return typeof el.className === 'string' && CARDRX.test(el.className); }
  function target(t) {
    if (!t || t.nodeType !== 1) t = t && t.parentElement;
    if (!t || !t.closest) return null;
    if (t.closest('canvas, [contenteditable=""], [contenteditable="true"], .leaflet-container')) return null;
    var b = t.closest(BTN), c = null, n = t, i = 0;
    while (n && n !== d.body && i++ < 14) { if (isCard(n)) { c = n; break; } n = n.parentElement; }
    var el = b && (!c || c.contains(b)) ? b : c;
    if (!el || el === d.body || el === root) return null;
    if (el.disabled || el.getAttribute('aria-disabled') === 'true' || optedOut(el) || el.matches(OWN) || el.closest('[data-dfx~="tilt"], [data-dfx~="depth"]')) return null;
    return { el: el, act: !!b && el === b };
  }

  // ------------------------------------------------------------------ press: tilt + depth + glare, spring back
  function tf(rx, ry, z) { return 'perspective(720px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) translateZ(' + z.toFixed(1) + 'px)'; }
  function lean(s, x, y) {
    var r = s.r, px = Math.max(0, Math.min(1, (x - r.left) / (r.width || 1))), py = Math.max(0, Math.min(1, (y - r.top) / (r.height || 1)));
    s.px = px; s.py = py;
    if (s.glare) { s.glare.style.setProperty('--gx', (px * 100).toFixed(1) + '%'); s.glare.style.setProperty('--gy', (py * 100).toFixed(1) + '%'); }
    if (!s.tilt) return;
    var k = s.max * (s.hover ? 0.5 : 1);
    // pressing a side pushes it away from the finger: rotateY + on the left, rotateX + at the bottom
    s.el.style.transform = tf((py - 0.5) * 2 * k, (0.5 - px) * 2 * k, s.hover ? 0 : s.depth);
    if (s.hover && s.mag) s.el.style.translate = ((px - 0.5) * 6).toFixed(1) + 'px ' + ((py - 0.5) * 4).toFixed(1) + 'px';
  }
  function begin(hit, e, hover) {
    var el = hit.el, t = tier();
    if (t === 'still') return null;
    var old = timers.get(el); if (old) { clearTimeout(old.t); finish(old.s); }
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height || r.height > innerHeight * 0.7) return null;
    var cs = W.getComputedStyle(el), big = r.width * r.height > 26000 || !hit.act;
    var s = { el: el, act: hit.act, hover: hover, r: r, x0: e.clientX, y0: e.clientY, id: e.pointerId, moved: 0,
      tilt: cs.transform === 'none' && !el.querySelector('canvas'), max: big ? 4.5 : 11, depth: big ? -6 : -14,
      mag: hover && !big && mq('(hover: hover) and (pointer: fine)'),
      inl: { transform: el.style.transform, transition: el.style.transition, position: el.style.position, translate: el.style.translate } };
    if (s.tilt) { el.style.transition = 'transform 140ms cubic-bezier(.2,.7,.3,1), translate 200ms ease-out'; el.style.willChange = 'transform'; }
    if (!NOKIDS.test(el.tagName)) {
      if (cs.position === 'static') el.style.position = 'relative';
      var g = d.createElement('span'); g.className = 'b3d-glare'; g.setAttribute('aria-hidden', 'true');
      el.appendChild(g); s.glare = g;
      raf(function () { if (s.glare) g.classList.add('on'); });
    }
    el.classList.add('b3d-pressed');
    if (!hover) {
      S.presses++;
      if (moving()) {
        var ic = el.querySelector(ICON);
        if (ic) { ic.classList.remove('b3d-flip'); void ic.offsetWidth; ic.classList.add('b3d-flip'); setTimeout(function () { ic.classList.remove('b3d-flip'); }, 900); }
      }
    }
    lean(s, e.clientX, e.clientY);
    return s;
  }
  function finish(s) {
    if (!s || s.done) return; s.done = true;
    var el = s.el, i = s.inl;
    el.style.transform = i.transform; el.style.transition = i.transition; el.style.position = i.position; el.style.translate = i.translate;
    el.style.willChange = '';
    if (!el.getAttribute('style')) el.removeAttribute('style');
    if (s.glare && s.glare.parentNode) s.glare.parentNode.removeChild(s.glare);
    s.glare = null;
    timers.delete(el);
  }
  function release(s, doBurst, now) {
    if (!s || s.done || s.leaving) return;
    s.leaving = true;
    if (s === cur) cur = null; if (s === hov) hov = null;
    var el = s.el;
    el.classList.remove('b3d-pressed');
    if (s.glare) s.glare.classList.remove('on');
    if (now) { finish(s); return; }
    if (s.tilt) {
      el.style.transition = 'transform 620ms var(--b3d-spring, cubic-bezier(.34,1.56,.64,1)), translate 420ms var(--b3d-spring, ease-out)';
      el.style.transform = tf(0, 0, 0);
      if (s.mag) el.style.translate = '0px 0px';
    }
    if (doBurst && s.act) burst(s.x, s.y, s.r);
    timers.set(el, { s: s, t: setTimeout(function () { finish(s); }, 660) });
  }

  function down(e) {
    if (stopped || (e.button && e.button > 0) || e.isPrimary === false) return;
    var hit = target(e.target); if (!hit) return;
    if (hov && hov.el === hit.el) { release(hov, false, true); }
    if (cur) release(cur, false);
    cur = begin(hit, e, false);
    if (cur) { cur.x = e.clientX; cur.y = e.clientY; }
  }
  var pend = null, pendRaf = 0;
  function move(e) {
    if (stopped) return;
    if (cur && e.pointerId === cur.id) {
      cur.x = e.clientX; cur.y = e.clientY;
      cur.moved = Math.max(cur.moved, Math.abs(e.clientX - cur.x0) + Math.abs(e.clientY - cur.y0));
      if (cur.moved > 14 && (!cur.act || e.pointerType !== 'mouse')) { release(cur, false); return; }  // a scroll, not a press
      pend = cur;
    } else if (e.pointerType === 'mouse' && !e.buttons) {
      var hit = target(e.target), el = hit && hit.el;
      if (hov && hov.el !== el) release(hov, false);
      if (el && hit.act && (!hov || hov.el !== el) && (!cur || cur.el !== el)) { hov = begin(hit, e, true); }
      if (hov) { hov.x = e.clientX; hov.y = e.clientY; pend = hov; }
    }
    if (pend && !pendRaf) pendRaf = raf(function () { pendRaf = 0; var p = pend; pend = null; if (p && !p.leaving) lean(p, p.x, p.y); });
  }
  function up(e) { if (cur && e.pointerId === cur.id) { cur.x = e.clientX; cur.y = e.clientY; release(cur, cur.moved <= 14); } }
  function cancel(e) { if (cur && e.pointerId === cur.id) release(cur, false); }
  function leave(e) { if (hov && (e.target === hov.el || hov.el.contains(e.target)) && !(e.relatedTarget && hov.el.contains(e.relatedTarget))) release(hov, false); }
  function key(e) {
    // a keyboard activation (Enter / Space) bursts from the button's centre: the same feedback without a finger
    if (stopped || e.detail !== 0 || !e.isTrusted) return;
    var hit = target(e.target); if (!hit || !hit.act) return;
    var r = hit.el.getBoundingClientRect(); burst(r.left + r.width / 2, r.top + r.height / 2, r);
  }

  // ------------------------------------------------------------------ the burst: one shared canvas, alive only while particles live
  var cv = null, cx = null, parts = [], rings = [], loopId = 0, last = 0, cw = 0, ch = 0, dpr = 1, frames = [];
  function canvas() {
    if (cv) return true;
    cv = d.createElement('canvas'); cv.className = 'b3d-burst'; cv.setAttribute('aria-hidden', 'true');
    cx = cv.getContext('2d'); if (!cx) { cv = null; return false; }
    d.body.appendChild(cv);
    undo.push(function () { if (cv && cv.parentNode) cv.parentNode.removeChild(cv); cv = null; });
    return true;
  }
  function size() {
    var t = tier(), r = Math.min(t === 'low' ? 1 : 2, W.devicePixelRatio || 1), w = innerWidth, h = innerHeight;
    if (w === cw && h === ch && r === dpr) return;
    cw = w; ch = h; dpr = r; cv.width = Math.round(w * r); cv.height = Math.round(h * r);
  }
  function burst(x, y, rect) {
    var t = tier();
    if (t === 'still' || !d.body || !isFinite(x) || !isFinite(y)) return false;
    if (!canvas()) return false;
    size();
    var n = t === 'ultra' ? 26 : t === 'high' ? 18 : 8;
    if (parts.length > 70) parts.splice(0, parts.length - 40);
    for (var i = 0; i < n; i++) {
      var a = Math.random() * Math.PI * 2, sp = 90 + Math.random() * 230, spark = i % 5 === 0;
      parts.push({ x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 40, z: Math.random(),
        life: 0, max: 0.42 + Math.random() * 0.32, c: COLORS[i % COLORS.length], s: spark ? 1.2 : 1.4 + Math.random() * 2.2, spark: spark });
    }
    var rr = rect ? Math.min(90, Math.max(rect.width, rect.height) * 0.7) : 46;
    rings.push({ x: x, y: y, life: 0, max: 0.5, r: rr });
    if (rings.length > 3) rings.shift();
    S.bursts++;
    if (!loopId) { last = 0; frames = []; loopId = raf(loop); }
    return true;
  }
  function loop(now) {
    loopId = 0;
    if (!cx) return;
    var dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
    if (last) { var ms = now - last; frames.push(ms); S.frames++; if (ms > S.maxFrameMs) S.maxFrameMs = Math.round(ms); }
    last = now;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cx.clearRect(0, 0, cw, ch);
    cx.globalCompositeOperation = 'lighter';
    for (var j = rings.length - 1; j >= 0; j--) {
      var g = rings[j]; g.life += dt; var k = g.life / g.max;
      if (k >= 1) { rings.splice(j, 1); continue; }
      cx.globalAlpha = (1 - k) * 0.55; cx.strokeStyle = '#7a7d80'; cx.lineWidth = 2 * (1 - k) + 0.5;
      cx.beginPath(); cx.arc(g.x, g.y, 8 + g.r * (1 - Math.pow(1 - k, 3)), 0, 6.2832); cx.stroke();
    }
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i]; p.life += dt; var f = p.life / p.max;
      if (f >= 1) { parts.splice(i, 1); continue; }
      p.vx *= 0.92; p.vy = p.vy * 0.92 + 260 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      cx.globalAlpha = (1 - f) * (0.55 + p.z * 0.45);
      cx.fillStyle = p.c; cx.strokeStyle = p.c;
      if (p.spark) { cx.lineWidth = p.s; cx.beginPath(); cx.moveTo(p.x, p.y); cx.lineTo(p.x - p.vx * 0.05, p.y - p.vy * 0.05); cx.stroke(); }
      else { var s = p.s * (1 - f * 0.5) * (0.7 + p.z * 0.6); cx.beginPath(); cx.arc(p.x, p.y, s, 0, 6.2832); cx.fill(); }
    }
    cx.globalAlpha = 1; cx.globalCompositeOperation = 'source-over';
    if (parts.length || rings.length) { loopId = raf(loop); return; }
    cx.clearRect(0, 0, cw, ch);
    // judge the burst's own frames: slow = step one tier down (never stored)
    if (frames.length >= 12) {
      var sum = 0; for (var q = 0; q < frames.length; q++) sum += frames[q];
      if (sum / frames.length > 30) { S.slowFrames++; stepDown('slow burst ' + Math.round(sum / frames.length) + ' ms'); }
    }
  }

  // ------------------------------------------------------------------ rings on primary buttons, coin-spinning icons (scan on idle, after DOM changes)
  var io = W.IntersectionObserver ? new IntersectionObserver(function (es) {
    for (var i = 0; i < es.length; i++) es[i].target.classList.toggle('b3d-vis', es[i].isIntersecting);
    if (!spinT && moving()) spinT = setTimeout(function () { spinT = 0; spinScan(); }, 180);
  }, { rootMargin: '40px' }) : null;
  if (io) undo.push(function () { io.disconnect(); });
  var ringed = [], spun = [], spinT = 0;
  function ringScan(scope) {
    var list = (scope || d).querySelectorAll(PRIMARY), todo = [], i, el;
    for (i = 0; i < list.length; i++) {                          // every style read first, then the writes: mixed, each button styled the whole page again
      el = list[i];
      if (el.__b3dRing || NOKIDS.test(el.tagName) || optedOut(el) || el.matches(OWN)) continue;
      var cs = W.getComputedStyle(el);
      if (cs.display !== 'none') { el.__b3dRing = true; todo.push({ el: el, pos: cs.position === 'static' }); }
    }
    for (i = 0; i < todo.length; i++) {
      el = todo[i].el;
      var s = d.createElement('span'); s.className = 'b3d-ring' + (PROP ? ' b3d-prop' : ''); s.setAttribute('aria-hidden', 'true');
      s.style.animationDelay = (-(ringed.length * 1.7) % 6).toFixed(1) + 's';
      var pos = todo[i].pos; if (pos) el.style.position = 'relative';
      el.appendChild(s); ringed.push({ el: el, s: s, pos: pos });
      if (io) io.observe(el); else el.classList.add('b3d-vis');
      S.rings++;
    }
  }
  var MAXSPIN = 10;
  function spinScan() {
    var want = moving(), i;
    if (!want) { for (i = 0; i < spun.length; i++) spun[i].classList.remove('b3d-spin'); return; }
    // candidates: icons in buttons; the first MAXSPIN that are on screen spin (the rest stay still: no layer for each)
    var list = d.querySelectorAll('button, .ag-btn, .ag-iconbtn, a.btn, a[class*="btn"], .chip, [role="button"]'), live = 0;
    for (i = 0; i < list.length && i < 300; i++) {
      var b = list[i], ic = b.querySelector(ICON);
      if (!ic || ic.__b3dSpin === false || optedOut(b) || b.matches(OWN)) continue;
      if (!ic.__b3dSpin) {
        ic.__b3dSpin = true; spun.push(ic);
        ic.style.setProperty('--b3d-delay', (-(spun.length * 2.3) % 8).toFixed(1) + 's');
        if (io) io.observe(ic); else ic.classList.add('b3d-vis');
      }
    }
    for (i = 0; i < spun.length; i++) {
      var vis = spun[i].classList.contains('b3d-vis') && spun[i].isConnected;
      spun[i].classList.toggle('b3d-spin', vis && live < MAXSPIN);
      if (vis && live < MAXSPIN) live++;
    }
    S.spins = live;
  }
  function scan(scope) { if (stopped) return; ringScan(scope); spinScan(); }
  var mo = null, moT = 0;
  if (W.MutationObserver) {
    mo = new MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) {
        var a = ms[i].addedNodes;
        for (var j = 0; j < a.length; j++) {
          var n = a[j];
          if (n.nodeType === 1 && !(typeof n.className === 'string' && /^b3d-/.test(n.className))) {
            if (!moT) moT = setTimeout(function () { moT = 0; idle(function () { scan(); }, 800); }, 250);
            return;
          }
        }
      }
    });
    undo.push(function () { mo.disconnect(); clearTimeout(moT); });
  }

  // ------------------------------------------------------------------ the ambient layer, on request: <body data-fx-ambient="nebula|field">
  function ambient() {
    var host = d.body && d.body.hasAttribute('data-fx-ambient') ? d.body : root.hasAttribute('data-fx-ambient') ? root : null;
    if (!host || W.OLYMPUS_AMBIENT || stopped) return;
    var kind = (host.getAttribute('data-fx-ambient') || 'nebula').trim() || 'nebula';
    if (kind === 'field') {
      if (W.ATMOS) return;
      d.body.setAttribute('data-atmos', '');
      var c = d.createElement('link'); c.rel = 'stylesheet'; c.href = BASE + 'atmos3d.css?v=' + V; d.head.appendChild(c);
      var a = d.createElement('script'); a.src = BASE + 'atmos3d.js?v=' + V; d.body.appendChild(a);
      return;
    }
    var s = d.createElement('script'); s.src = BASE + 'ambient3d.js?v=' + V; s.async = true; d.body.appendChild(s);
  }

  // ------------------------------------------------------------------ the one probe: 40 frames a few seconds after load; slow = one tier down
  function probe() {
    if (!moving() || d.hidden) return;
    var n = 0, t0 = 0, prev = 0, worst = 0;
    function f(now) {
      if (stopped) return;
      if (prev) worst = Math.max(worst, now - prev); else t0 = now;
      prev = now;
      if (++n < 41) { raf(f); return; }
      var mean = (now - t0) / 40; S.probeMs = Math.round(mean * 10) / 10;
      if (mean > 28) stepDown('slow probe ' + Math.round(mean) + ' ms');
    }
    raf(f);
  }

  // ------------------------------------------------------------------ start / follow / stop
  function start() {
    if (!d.body) { d.addEventListener('DOMContentLoaded', start, { once: true }); return; }
    var opt = { passive: true, capture: true };
    on(d, 'pointerdown', down, opt); on(d, 'pointermove', move, opt); on(d, 'pointerup', up, opt);
    on(d, 'pointercancel', cancel, opt); on(d, 'pointerout', leave, opt); on(d, 'click', key, opt);
    on(W, 'scroll', function () { if (cur && cur.act === false) release(cur, false); if (hov) release(hov, false); }, { passive: true });
    on(W, 'storage', function (e) { if (!e.key || e.key === 'jfx' || e.key === 'oly.fx') apply(); });
    try { var m = W.matchMedia('(prefers-reduced-motion: reduce)'); if (m.addEventListener) { m.addEventListener('change', apply); undo.push(function () { m.removeEventListener('change', apply); }); } } catch (e) { /* old browser */ }
    try { if (W.OLYMPUS && W.OLYMPUS.onFx) W.OLYMPUS.onFx(function () { apply(); }); } catch (e) { /* no kit */ }
    try { if (W.OLYMPUS && W.OLYMPUS.onPower) W.OLYMPUS.onPower(function () { apply(); }); } catch (e) { /* no kit */ }
    apply();
    scan();
    if (mo) mo.observe(d.body, { childList: true, subtree: true });
    ambient();
    setTimeout(function () { idle(probe, 2000); }, 2500);
  }
  function stop() {
    if (stopped) return; stopped = true;
    if (cur) release(cur, false, true); if (hov) release(hov, false, true);
    if (loopId && W.cancelAnimationFrame) W.cancelAnimationFrame(loopId); loopId = 0; parts = []; rings = [];
    for (var i = 0; i < ringed.length; i++) {
      var r = ringed[i]; if (r.s.parentNode) r.s.parentNode.removeChild(r.s);
      if (r.pos) r.el.style.position = ''; r.el.classList.remove('b3d-vis'); r.el.__b3dRing = false;
    }
    for (i = 0; i < spun.length; i++) { spun[i].classList.remove('b3d-spin', 'b3d-vis', 'b3d-flip'); spun[i].style.removeProperty('--b3d-delay'); spun[i].__b3dSpin = undefined; }
    ringed = []; spun = [];
    while (undo.length) { try { undo.pop()(); } catch (e) { /* keep going */ } }
    root.removeAttribute('data-b3d');
  }

  W.OLYMPUS_BTN3D = {
    version: 1,
    tier: tier,
    stats: function () { S.tier = tier(); S.live = parts.length; S.canvas = !!cv; return JSON.parse(JSON.stringify(S)); },
    burst: function (x, y) { return burst(x, y, null); },
    scan: function () { scan(); },
    stop: stop
  };
  start();
})();
