/* HOMEWORLD (fx10 lane 7). Mount: <div data-homeworld> whose children are the arena cards (links or elements holding a link).
   Floating glass islands in a starfield: idle float, parallax (device tilt, else touch/mouse drag), tap = camera flies INTO the island
   (zoom + roll + light streak) then hands to OLYMPUS_WARP.go(url) when present, else navigates. Pull down at the top of the page
   (or the 44px button) = zoom OUT to see every island. Reads only the DOM; invents nothing. ES5, no WebGL, canvas 2D stars (dpr<=2).
   Calm (reduced motion, 'jfx'/'oly.fx'/'oly.warp' = off): static islands, plain fade-out then navigate.
   API: OlyHomeWorld.mount(el), .unmount(el), .zoomOut(bool). Events: none. Opt out: data-hw-off on the container. */
(function () {
  'use strict';
  if (window.OlyHomeWorld) return;
  var D = document, H = D.documentElement, inst = [];
  function calm() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) {}
    try { var a = localStorage.getItem('jfx') || localStorage.getItem('oly.fx'); if (a === 'off') return true; if (localStorage.getItem('oly.warp') === 'off') return true; } catch (e) {}
    return H.getAttribute('data-oly-fx-ui') === 'off';
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function ease(t) { return t * t * t; }
  function linkOf(it) { return it.tagName === 'A' ? it : it.querySelector('a[href]'); }

  function mount(box) {
    if (!box || box.__hw) return; box.__hw = 1;
    var kids = [].slice.call(box.children).filter(function (c) { return c.nodeType === 1; });
    if (!kids.length) return;
    var isCalm = calm(), reduce = isCalm;
    if (isCalm) box.setAttribute('data-hw-calm', '');
    var stage = D.createElement('div'); stage.className = 'hw-stage';
    kids.forEach(function (k, i) {
      k.classList.add('hw-isle');
      var fx = k.getAttribute('data-dfx'); if (fx) k.setAttribute('data-dfx', fx.replace(/\b(tilt|depth)\b/g, '').replace(/\s+/g, ' ').trim());
      k.style.setProperty('--hz', [34, -10, 18, -26, 40, 6][i % 6] + 'px');
      k.style.setProperty('--hd', (6 + (i * 1.3) % 3).toFixed(1) + 's');
      k.style.setProperty('--hl', (-i * 1.1).toFixed(1) + 's');
      stage.appendChild(k);
    });
    var cv = D.createElement('canvas'); cv.className = 'hw-stars'; cv.setAttribute('aria-hidden', 'true');
    box.insertBefore(cv, box.firstChild);
    ['hw-c1', 'hw-c2', 'hw-c3'].forEach(function (c) { var d = D.createElement('i'); d.className = 'hw-cloud ' + c; d.setAttribute('aria-hidden', 'true'); box.appendChild(d); });
    box.appendChild(stage);
    var btn = D.createElement('button'); btn.type = 'button'; btn.className = 'hw-btn'; btn.setAttribute('aria-label', 'Zoom out to see every island'); btn.textContent = '⤢'; box.appendChild(btn);
    var hint = D.createElement('span'); hint.className = 'hw-hint'; hint.textContent = 'Pull down to zoom out'; box.appendChild(hint);
    setTimeout(function () { if (hint.parentNode) hint.style.transition = 'opacity .8s', hint.style.opacity = 0; }, 4500);

    var S = { rx: 0, ry: 0, trx: 0, try_: 0, z: 1, tz: 1, tx: 0, ty: 0, roll: 0, out: false, pull: 0, fly: null, vis: true, t: 0, raf: 0, drag: null };
    var stars = [], ctx = null, cw = 0, ch = 0, dpr = 1;
    function sizeCv() {
      dpr = Math.min(2, window.devicePixelRatio || 1); var r = cv.getBoundingClientRect(); cw = Math.max(1, r.width); ch = Math.max(1, r.height);
      cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr); ctx = cv.getContext && cv.getContext('2d');
      if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (!stars.length) for (var i = 0; i < 90; i++) stars.push({ x: Math.random() * 2 - 1, y: Math.random() * 2 - 1, d: .15 + Math.random() * .85, p: Math.random() * 6.28, c: i % 11 === 0 ? '#f1c14b' : i % 7 === 0 ? '#9d59ee' : '#ffffff' });
    }
    function drawStars(t) {
      if (!ctx) return; ctx.clearRect(0, 0, cw, ch);
      var zs = S.z, ox = S.ry * 2.4, oy = -S.rx * 2.4;
      for (var i = 0; i < stars.length; i++) {
        var s = stars[i], k = 1 + (zs - 1) * s.d * 1.2, x = cw / 2 + (s.x * cw / 2) * k + ox * s.d * 6, y = ch / 2 + (s.y * ch / 2) * k + oy * s.d * 6;
        if (x < -4 || y < -4 || x > cw + 4 || y > ch + 4) continue;
        var tw = reduce ? 1 : .6 + .4 * Math.sin(t / 700 + s.p), r = (.5 + s.d * 1.3) * Math.max(1, zs * .8);
        ctx.globalAlpha = (.25 + s.d * .7) * tw; ctx.fillStyle = s.c;
        if (S.fly && zs > 1.4) { ctx.fillRect(x - r * .5, y - r * .5, r, r + (zs - 1.4) * 5 * s.d); } else { ctx.beginPath(); ctx.arc(x, y, r, 0, 6.283); ctx.fill(); }
      }
      ctx.globalAlpha = 1;
    }
    function apply() {
      stage.style.transform = 'translate3d(' + S.tx.toFixed(1) + 'px,' + S.ty.toFixed(1) + 'px,0) scale(' + S.z.toFixed(3) + ') rotateX(' + S.rx.toFixed(2) + 'deg) rotateY(' + S.ry.toFixed(2) + 'deg) rotateZ(' + S.roll.toFixed(2) + 'deg)';
    }
    function frame(now) {
      S.raf = 0; if (!S.vis || D.hidden) return;
      var f = S.fly;
      if (f) {
        var p = clamp((now - f.t0) / f.ms, 0, 1), e = ease(p);
        S.z = 1 + f.gain * e; S.tx = f.dx * -S.z * e; S.ty = f.dy * -S.z * e; S.ry = f.ry0 + 16 * e; S.rx = f.rx0 * (1 - e); S.roll = -5 * e;
        f.el.style.opacity = '';
        var st = f.streak; st.style.opacity = (Math.min(1, p * 1.6) * .95).toFixed(2); st.style.transform = 'scale(' + (1 + p * 1.8).toFixed(3) + ')';
        if (p >= 1 && !f.done) { f.done = 1; go(f); }
      } else {
        var out = S.out ? .74 : 1, pullz = 1 - clamp(S.pull / 400, 0, .3);
        S.tz = S.drag && S.drag.pull ? Math.min(out, pullz) : out;
        S.z += (S.tz - S.z) * .12; S.rx += (S.trx - S.rx) * .09; S.ry += (S.try_ - S.ry) * .09;
        S.rx += ((S.out ? 14 : 0) - 0) * 0; S.ty = 0; S.tx = 0; S.roll = 0;
      }
      apply(); drawStars(now);
      // day-olyperf: lite (OlyPerf: this phone could not hold 45 fps) = once the stage has eased home and nothing is held or flying,
      // the stars hold still until the next touch / tilt; full keeps the drift. The loop rides OlyPerf's shared loop (never off screen).
      var rest = PF && PF.tier !== 'full' && !f && !S.drag && Math.abs(S.tz - S.z) < .002 && Math.abs(S.trx - S.rx) < .02 && Math.abs(S.try_ - S.ry) < .02;
      if ((!reduce && !rest) || f) S.raf = NEXT(frame);
    }
    var PF = window.OlyPerf, NEXT = PF && PF.frame ? function (fn) { return PF.frame(fn, box); } : function (fn) { return requestAnimationFrame(fn); };
    if (PF) PF.on(function () { kick(); });
    function kick() { if (!S.raf && S.vis && !D.hidden) S.raf = NEXT(frame); }

    function go(f) {
      var url = f.url, W = window.OLYMPUS_WARP;
      setTimeout(function () { if (W && W.go) { try { W.go(url, { x: f.sx, y: f.sy }); return; } catch (e) {} } location.href = url; }, 60);
      setTimeout(function () { if (document.contains(box) && S.fly) location.href = url; }, 2200);
    }
    function fly(it, ev) {
      var t = ev && ev.target && ev.target.closest && ev.target.closest('a[href]'), a = t && it.contains(t) ? t : linkOf(it); if (!a || S.fly) return; var url = a.href;
      var br = it.getBoundingClientRect(), sr = stage.getBoundingClientRect();
      var sx = br.left + br.width / 2, sy = br.top + br.height / 2;
      if (isCalm) { box.style.transition = 'opacity .18s'; box.style.opacity = 0; setTimeout(function () { var W = window.OLYMPUS_WARP; if (W && W.go) W.go(url); else location.href = url; }, 180); return; }
      var st = D.createElement('div'); st.className = 'hw-streak'; st.style.setProperty('--sx', (sx / innerWidth * 100).toFixed(1) + '%'); st.style.setProperty('--sy', (sy / innerHeight * 100).toFixed(1) + '%'); D.body.appendChild(st);
      H.classList.add('hw-flying'); it.classList.add('hw-pick'); box.setAttribute('data-hw-fly', '');
      var gain = clamp(Math.max(innerWidth / br.width, 2.2), 2.2, 4.2) * 1.0;
      S.fly = { el: it, t0: performance.now(), ms: 520, dx: sx - (sr.left + sr.width / 2), dy: sy - (sr.top + sr.height / 2), gain: gain, ry0: S.ry, rx0: S.rx, url: url, sx: sx, sy: sy, streak: st };
      kick();
    }
    box.addEventListener('click', function (ev) {
      if (ev.defaultPrevented || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button || (ev.target.closest && ev.target.closest('.hw-btn'))) return;
      var it = ev.target.closest && ev.target.closest('.hw-isle');
      if (!it && D.elementsFromPoint) { var els = D.elementsFromPoint(ev.clientX, ev.clientY); for (var q = 0; q < els.length; q++) if (els[q].classList && els[q].classList.contains('hw-isle')) { it = els[q]; break; } }   // 3D hit-test: the click can land on the stage
      if (!it || it.parentNode !== stage || !linkOf(it)) return;
      if (S.drag && S.drag.moved) { ev.preventDefault(); return; }
      ev.preventDefault(); ev.stopPropagation(); S.out = false; fly(it, ev);
    }, true);
    btn.addEventListener('click', function () { api.zoomOut(!S.out, box); askMotion(); });

    // parallax: device tilt when allowed, else drag/hover
    var tilt = false;
    function onTilt(e) { if (e.gamma == null) return; tilt = true; S.try_ = clamp(e.gamma, -30, 30) * .3; S.trx = clamp((e.beta || 45) - 45, -30, 30) * -.22; kick(); }
    var asked = false;
    function askMotion() {
      if (asked || reduce) return; asked = true; var DO = window.DeviceOrientationEvent;
      try { if (DO && typeof DO.requestPermission === 'function') DO.requestPermission().then(function (r) { if (r === 'granted') addEventListener('deviceorientation', onTilt); }, function () {}); else if (DO) addEventListener('deviceorientation', onTilt); } catch (e) {}
    }
    box.addEventListener('pointerdown', function (e) {
      if (reduce || S.fly) return; askMotion();
      S.drag = { x: e.clientX, y: e.clientY, moved: false, pull: false, top: (window.scrollY || H.scrollTop || 0) <= 2 };
    });
    addEventListener('pointermove', function (e) {
      var d = S.drag; if (reduce || S.fly) return;
      if (!d) { if (e.pointerType === 'mouse' && S.vis) { var r = box.getBoundingClientRect(); if (e.clientY > r.top && e.clientY < r.bottom) { S.try_ = ((e.clientX - r.left) / r.width - .5) * 12; S.trx = -((e.clientY - r.top) / r.height - .5) * 8; kick(); } } return; }
      var dx = e.clientX - d.x, dy = e.clientY - d.y;
      if (Math.abs(dx) + Math.abs(dy) > 8) d.moved = true;
      if (!tilt) S.try_ = clamp(dx * .12, -16, 16);
      if (d.top && dy > 0 && Math.abs(dy) > Math.abs(dx)) { d.pull = true; S.pull = dy; }
      kick();
    }, { passive: true });
    function end() {
      var d = S.drag; if (!d) return;
      if (d.pull && S.pull > 70) S.out = true; else if (d.moved && S.out && S.pull <= 0) S.out = S.out;
      S.pull = 0; if (!tilt) S.try_ = 0; S.drag = null; if (d.moved) { var dd = d; S.drag = { moved: true }; setTimeout(function () { if (S.drag && S.drag.moved) S.drag = null; }, 60); } kick();
    }
    addEventListener('pointerup', end); addEventListener('pointercancel', end);
    box.addEventListener('touchmove', function () { /* pan-y keeps native scroll */ }, { passive: true });
    box.addEventListener('dblclick', function () { S.out = false; kick(); });
    D.addEventListener('visibilitychange', kick);
    addEventListener('pageshow', function (e) { if (e.persisted) { S.fly = null; S.z = 1; box.removeAttribute('data-hw-fly'); H.classList.remove('hw-flying'); [].forEach.call(D.querySelectorAll('.hw-streak'), function (n) { n.remove(); }); [].forEach.call(kids, function (k) { k.classList.remove('hw-pick'); }); kick(); } });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { S.vis = es[0].isIntersecting; if (S.vis) kick(); }).observe(box);
    if ('ResizeObserver' in window) new ResizeObserver(function () { sizeCv(); drawStars(performance.now()); }).observe(box); else addEventListener('resize', sizeCv);
    sizeCv(); drawStars(0); apply(); kick();
    S.api = { out: function (b) { S.out = b == null ? !S.out : !!b; kick(); } };
    box.__hwS = S; inst.push(S);
  }
  var api = {
    mount: mount,
    unmount: function (box) { /* static page: reload to remove */ if (box) box.removeAttribute('data-homeworld'); },
    zoomOut: function (b, box) { var el = box || D.querySelector('[data-homeworld]'); if (el && el.__hwS) { el.__hwS.api.out(b); if (el.hasAttribute('data-hw-calm')) {} } }
  };
  window.OlyHomeWorld = api;
  function scan() { [].forEach.call(D.querySelectorAll('[data-homeworld]:not([data-hw-off])'), mount); }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', scan); else scan();
})();
