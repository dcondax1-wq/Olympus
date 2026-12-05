/* NUM3D (fx10 lane numbers). Self-contained, no deps. Auto-attaches; API: window.OlyNum = { set(el,v), celebrate(el,opts), scan(root), flip(el,on) }.
   [data-num3d="1234.5"]  odometer. Optional: data-num3d-fmt="usd"(default)|"int"|"dec", data-num3d-sign (show +), data-num3d-dec="2".
        Change the attribute (or OlyNum.set) and each digit rolls on a 3D drum, mint flash up / red flash down. Non-number text is shown plain.
   [data-flip3d]  card: children [data-flip-front] + [data-flip-back] (wrapped automatically). Tap / Enter / Space flips with a spring + light sweep.
   [data-tilt]    any card: touch/mouse lean toward the finger, press-in, moving specular highlight. No permission needed.
   Off: reduced motion, html[data-oly-fx-ui=off], localStorage oly.fx = off -> plain text / instant flip / no lean. Reads nothing but the DOM. */
(function () {
  'use strict';
  if (window.OlyNum) return;
  var doc = document, root = doc.documentElement;
  function off() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) {}
    try { if (localStorage.getItem('oly.fx') === 'off') return true; } catch (e) {}
    return root.getAttribute('data-oly-fx-ui') === 'off';
  }
  var DPR = Math.min(2, window.devicePixelRatio || 1);
  var vis = typeof IntersectionObserver === 'function';
  var io = vis ? new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting && e.target.__n3 && e.target.__n3.wait) { e.target.__n3.wait = 0; void e.target.offsetWidth; roll(e.target, 1); io.unobserve(e.target); } }); }, { threshold: 0.2 }) : null;

  /* ---------------- odometer ---------------- */
  function fmt(el, v) {
    var f = el.getAttribute('data-num3d-fmt') || 'usd', dec = +(el.getAttribute('data-num3d-dec') || 0), sg = el.hasAttribute('data-num3d-sign');
    var a = Math.abs(v), s = a.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
    var neg = v < 0 && +a.toFixed(dec) !== 0, pre = f === 'usd' ? '$' : '';
    return (neg ? '-' : sg && v > 0 ? '+' : '') + pre + s;
  }
  function parse(el) {
    var raw = el.getAttribute('data-num3d'); if (raw === null || raw === '') return null;
    var n = parseFloat(String(raw).replace(/[$,+\s]/g, '')); return isFinite(n) ? n : null;
  }
  function mkDigit(ang) {
    var d = doc.createElement('span'); d.className = 'n3-d'; d.setAttribute('aria-hidden', 'true');
    var dr = doc.createElement('span'); dr.className = 'n3-drum';
    for (var i = 0; i < 10; i++) { var f = doc.createElement('span'); f.className = 'n3-f'; f.style.setProperty('--a', (i * -36) + 'deg'); f.textContent = i; dr.appendChild(f); }
    d.appendChild(dr); d.__dr = dr; d.__ang = ang || 0; d.__dg = 0; dr.style.transform = 'translateZ(calc(var(--n3-r, 1.7em) * -1)) rotateX(' + d.__ang + 'deg)';
    return d;
  }
  function roll(el, dirIn) {
    var st = el.__n3, txt = st.text, old = st.slots, i, j, up = dirIn, flour = st.init; st.init = 0;
    var h = el.getBoundingClientRect().height || 40; el.style.setProperty('--n3-r', (h * 0.56 / Math.tan(Math.PI / 10) * 1) + 'px');
    // align from the right so $999 -> $1,000 keeps the units drums
    var kids = []; for (i = txt.length - 1, j = old.length - 1; i >= 0; i--, j--) {
      var ch = txt.charAt(i), isD = ch >= '0' && ch <= '9', o = j >= 0 ? old[j] : null, s;
      if (isD) { s = o && o.d ? o : { d: mkDigit(0), el: null }; s.el = s.d; s.dig = +ch; }
      else { s = { d: null, el: o && !o.d ? o.el : doc.createElement('span') }; s.el.className = 'n3-s'; s.el.textContent = ch; s.el.setAttribute('aria-hidden', 'true'); }
      kids.unshift(s);
    }
    st.slots = kids; while (el.firstChild) el.removeChild(el.firstChild);
    kids.forEach(function (s) { el.appendChild(s.el); });
    var n = kids.filter(function (s) { return s.d; }).length, k = 0;
    kids.forEach(function (s) {
      if (!s.d) return; var d = s.d, tgt = s.dig * 36, cur = ((d.__ang % 360) + 360) % 360, delta = ((tgt - cur) % 360 + 360) % 360;
      if (up < 0) delta = delta === 0 ? 0 : delta - 360; else if (flour && s.dig !== 0) delta += 360;
      d.__ang += delta; d.__dr.style.transitionDelay = ((n - 1 - k) * 55) + 'ms'; // units roll first, big digits last
      d.__dr.style.transform = 'translateZ(calc(var(--n3-r, 1.7em) * -1)) rotateX(' + d.__ang + 'deg)'; k++;
    });
  }
  function buildOnly(el, txt) { // drums at 0 until the element is on screen (then roll() spins them up)
    var st = el.__n3, i; for (i = 0; i < txt.length; i++) {
      var ch = txt.charAt(i), s;
      if (ch >= '0' && ch <= '9') { s = { d: mkDigit(0), dig: 0 }; s.el = s.d; } else { s = { d: null, el: doc.createElement('span') }; s.el.className = 'n3-s'; s.el.textContent = ch; s.el.setAttribute('aria-hidden', 'true'); }
      st.slots.push(s); el.appendChild(s.el);
    }
    st.init = 1;
  }
  function plain(el, v) {
    var t = v === null ? (el.getAttribute('data-num3d-text') || el.textContent) : fmt(el, v);
    el.className = (el.className.replace(/\bn3[\w-]*/g, '') + ' n3 n3-plain'); el.textContent = t; el.__n3 = { plain: 1, val: v };
  }
  function flash(el, cls) {
    el.classList.remove('n3-up', 'n3-dn', 'n3-pulse'); void el.offsetWidth;
    el.classList.add(cls, 'n3-pulse'); clearTimeout(el.__n3t); el.__n3t = setTimeout(function () { el.classList.remove('n3-up', 'n3-dn', 'n3-pulse'); }, 1100);
  }
  function render(el) {
    var v = parse(el), prev = el.__n3 && !el.__n3.plain ? el.__n3.val : null, st = el.__n3;
    if (v === null || off()) { plain(el, v); if (v !== null) el.setAttribute('aria-label', fmt(el, v)); return; }
    var t = fmt(el, v);
    if (!st || st.plain) { // first draw: all drums start at 0 and spin up to the value when it is on screen
      if (!el.classList.contains('n3')) el.classList.add('n3'); el.classList.remove('n3-plain');
      while (el.firstChild) el.removeChild(el.firstChild);
      st = el.__n3 = { slots: [], val: v, text: t, init: 1 }; el.setAttribute('role', 'text'); el.setAttribute('aria-label', t);
      if (io) { st.wait = 1; st.slots = []; buildOnly(el, t); io.observe(el); } else { void el.offsetWidth; roll(el, 1); } return;
    }
    if (t === st.text) return;
    var dir = v > st.val ? 1 : -1; st.val = v; st.text = t; el.setAttribute('aria-label', t);
    roll(el, dir); flash(el, dir > 0 ? 'n3-up' : 'n3-dn');
  }
  var mo = typeof MutationObserver === 'function' ? new MutationObserver(function (ms) { ms.forEach(function (m) { if (m.target.hasAttribute && m.target.hasAttribute('data-num3d')) render(m.target); }); }) : null;
  function wireNum(el) { if (el.__n3w) return; el.__n3w = 1; if (mo) mo.observe(el, { attributes: true, attributeFilter: ['data-num3d', 'data-num3d-fmt', 'data-num3d-dec', 'data-num3d-sign'] }); render(el); }

  /* ---------------- flip card ---------------- */
  function flip(el, on) {
    on = on === undefined ? !el.classList.contains('on') : !!on; el.classList.toggle('on', on); el.setAttribute('aria-pressed', on ? 'true' : 'false');
    if (!off()) { el.classList.remove('sweep'); void el.offsetWidth; el.classList.add('sweep'); }
    var fr = el.querySelector('.f3-fr'), bk = el.querySelector('.f3-bk'); if (fr) fr.setAttribute('aria-hidden', on ? 'true' : 'false'); if (bk) bk.setAttribute('aria-hidden', on ? 'false' : 'true');
  }
  function wireFlip(el) {
    if (el.__f3) return; el.__f3 = 1; el.classList.add('f3');
    var fr = el.querySelector('[data-flip-front]'), bk = el.querySelector('[data-flip-back]'); if (!fr || !bk) return;
    var inn = doc.createElement('div'); inn.className = 'f3-in'; fr.classList.add('f3-fr'); bk.classList.add('f3-bk');
    el.insertBefore(inn, fr); inn.appendChild(fr); inn.appendChild(bk);
    var sw = doc.createElement('span'); sw.className = 'f3-sw'; sw.setAttribute('aria-hidden', 'true'); el.appendChild(sw);
    el.setAttribute('role', 'button'); el.setAttribute('tabindex', '0'); el.setAttribute('aria-pressed', 'false'); bk.setAttribute('aria-hidden', 'true');
    el.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('a,button,input,select,textarea')) return; flip(el); });
    el.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); flip(el); } });
  }

  /* ---------------- tilt ---------------- */
  function wireTilt(el) {
    if (el.__n3tilt) return; el.__n3tilt = 1;
    var spec = doc.createElement('span'); spec.className = 'n3-spec'; spec.setAttribute('aria-hidden', 'true'); el.appendChild(spec);
    var id = null, raf = 0, px = 0, py = 0, max = +(el.getAttribute('data-tilt') || 9) || 9;
    function apply() {
      raf = 0; var r = el.__r || el.getBoundingClientRect(), x = (px - r.left) / r.width, y = (py - r.top) / r.height;
      x = Math.max(0, Math.min(1, x)); y = Math.max(0, Math.min(1, y));
      var s = el.style; s.setProperty('--n3-ry', ((x - .5) * 2 * max).toFixed(2) + 'deg'); s.setProperty('--n3-rx', ((.5 - y) * 2 * max).toFixed(2) + 'deg');
      s.setProperty('--n3-tx', ((x - .5) * 6).toFixed(1) + 'px'); s.setProperty('--n3-ty', ((y - .5) * 6).toFixed(1) + 'px');
      s.setProperty('--n3-mx', (x * 100).toFixed(0) + '%'); s.setProperty('--n3-my', (y * 100).toFixed(0) + '%');
    }
    function end() { if (id === null) return; id = null; el.classList.remove('n3-live'); var s = el.style; ['--n3-rx', '--n3-ry', '--n3-tx', '--n3-ty', '--n3-sc'].forEach(function (p) { s.removeProperty(p); }); }
    el.addEventListener('pointerdown', function (e) { if (off() || (e.pointerType === 'mouse' && e.button)) return; id = e.pointerId; el.__r = el.getBoundingClientRect(); el.classList.add('n3-live'); el.style.setProperty('--n3-sc', '.965'); px = e.clientX; py = e.clientY; apply(); });
    el.addEventListener('pointermove', function (e) { if (id === null || e.pointerId !== id) return; px = e.clientX; py = e.clientY; if (!raf) raf = requestAnimationFrame(apply); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (n) { el.addEventListener(n, end); });
  }

  /* ---------------- celebrate ---------------- */
  var burst = null;
  function celebrate(el, o) {
    o = o || {}; var r = el && el.getBoundingClientRect ? el.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 3, width: 0, height: 0 };
    try { if (navigator.vibrate) navigator.vibrate([18, 30, 18]); } catch (e) {}
    if (el && el.classList) { el.classList.remove('n3-ring'); void el.offsetWidth; el.classList.add('n3-ring'); }
    if (off()) return;
    var cx = r.left + r.width / 2, cy = r.top + r.height / 2, N = Math.min(110, o.count || 90), P = [], i;
    var cols = ['#9d59ee', '#f1c14b', '#77db89', '#ffffff', '#c79bff'];
    for (i = 0; i < N; i++) {
      var a = -Math.PI / 2 + (Math.random() - .5) * 2.6, sp = 5 + Math.random() * 9, coin = i % 4 === 0;
      P.push({ x: cx, y: cy, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 2, w: coin ? 9 : 6 + Math.random() * 6, h: coin ? 9 : 10 + Math.random() * 8, ph: Math.random() * 6.28, sp: .15 + Math.random() * .25, rot: Math.random() * 6.28, vr: (Math.random() - .5) * .35, c: coin ? '#f1c14b' : cols[i % cols.length], coin: coin });
    }
    var cv = burst; if (!cv) { cv = burst = doc.createElement('canvas'); cv.className = 'n3-burst'; cv.setAttribute('aria-hidden', 'true'); doc.body.appendChild(cv); }
    var W = innerWidth, H = innerHeight; cv.width = W * DPR; cv.height = H * DPR; var g = cv.getContext('2d'); if (!g) { cv.remove(); burst = null; return; }
    g.setTransform(DPR, 0, 0, DPR, 0, 0); var t0 = performance.now(), run = ++celebrate.id;
    (function step(now) {
      if (run !== celebrate.id) return; var t = now - t0; g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
      for (var k = 0; k < P.length; k++) {
        var p = P[k]; p.vy += .32; p.vx *= .985; p.x += p.vx; p.y += p.vy; p.rot += p.vr; p.ph += p.sp;
        var al = Math.max(0, 1 - Math.max(0, t - 1500) / 800); if (al <= 0) continue; var fl = Math.cos(p.ph);
        g.save(); g.translate(p.x, p.y); g.rotate(p.rot); g.globalAlpha = al * (.55 + .45 * Math.abs(fl)); g.fillStyle = p.c;
        if (p.coin) { g.scale(Math.max(.12, Math.abs(fl)), 1); g.beginPath(); g.arc(0, 0, p.w / 2, 0, 6.283); g.fill(); g.lineWidth = 1.2; g.strokeStyle = '#fff3c4'; g.stroke(); }
        else { g.scale(1, Math.max(.15, Math.abs(fl))); g.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); }
        g.restore();
      }
      if (t < 2300) requestAnimationFrame(step); else { cv.remove(); burst = null; }
    })(t0);
  }
  celebrate.id = 0;

  /* ---------------- wiring ---------------- */
  function scan(r) {
    r = r || doc; var q = function (s) { return Array.prototype.slice.call(r.querySelectorAll(s)); };
    q('[data-num3d]').forEach(wireNum); q('[data-flip3d]').forEach(wireFlip); q('[data-tilt]').forEach(wireTilt);
  }
  function set(el, v) { if (el) el.setAttribute('data-num3d', v === null || v === undefined ? '' : String(v)); }
  window.OlyNum = { set: set, celebrate: celebrate, scan: scan, flip: flip, off: off };
  var dm = typeof MutationObserver === 'function' ? new MutationObserver(function (ms) { var add = false; ms.forEach(function (m) { if (m.addedNodes.length) add = true; }); if (add) { clearTimeout(dm.__t); dm.__t = setTimeout(scan, 60); } }) : null;
  function boot() { scan(); if (dm) dm.observe(doc.body, { childList: true, subtree: true }); }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', boot); else boot();
})();
