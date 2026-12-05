/* ACCT3D (fx10 lane 4): the account cards as a swipeable 3D cover-flow ring.
   Use: <div data-acct3d> + cards as direct children, each  [data-frac="0..1"] [data-ring="62%"] [data-ring-label="to pass"]  (frac/ring optional).
   Reads nothing but the DOM it is given; invents no numbers. The cards stay a real list in the DOM (role=list/listitem), keyboard + VoiceOver work.
   Tap the front card: window.OlyZoom.open(card) if present, else it expands in place. Tap a side card: it swings to the front.
   Off / reduced motion / no 3D (localStorage jfx=off, OLYMPUS.fx()=='off', prefers-reduced-motion): a flat scroll-snap row, same cards, same rings (static).
   API: window.ACCT3D = { init(root?), go(root, i), state(root) }.  Event 'acct3d:front' (detail {index, card}) on the container. */
(function () {
  'use strict';
  if (window.ACCT3D) return;
  var D2R = Math.PI / 180;
  function flat() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) { /* ok */ }
    try { var O = window.OLYMPUS; if (O && O.fx) return O.fx() === 'off'; } catch (e) { /* ok */ }
    try { return localStorage.getItem('jfx') === 'off'; } catch (e) { return false; }
  }
  function el(t, c) { var e = document.createElement(t); if (c) e.className = c; return e; }
  var NS = 'http://www.w3.org/2000/svg';

  function ringSvg(card) {
    var f = parseFloat(card.getAttribute('data-frac'));
    if (!isFinite(f)) return null;
    f = Math.max(0, Math.min(1, f));
    var w = el('div', 'a3-ring'); w.setAttribute('aria-hidden', 'true');
    var s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 48 48');
    function c(cls) { var k = document.createElementNS(NS, 'circle'); k.setAttribute('cx', 24); k.setAttribute('cy', 24); k.setAttribute('r', 20); k.setAttribute('class', cls); return k; }
    var tr = c('a3-rt'), fg = c('a3-rf');
    fg.style.setProperty('--a3-f', f); s.appendChild(tr); s.appendChild(fg); w.appendChild(s);
    var t = el('span', 'a3-rn'); t.textContent = card.getAttribute('data-ring') || Math.round(f * 100) + '%'; w.appendChild(t);
    var l = card.getAttribute('data-ring-label');
    if (l) { var u = el('span', 'a3-rl'); u.textContent = l; w.appendChild(u); }
    return w;
  }

  function init(root) {
    root = root || document;
    var list = root.querySelectorAll ? root.querySelectorAll('[data-acct3d]') : [];
    if (root.matches && root.matches('[data-acct3d]')) list = [root];
    for (var i = 0; i < list.length; i++) build(list[i]);
  }

  function build(box) {
    if (box.__a3) return;
    var cards = [].slice.call(box.children).filter(function (c) { return !c.classList.contains('a3-dots') && !c.classList.contains('a3-stage'); });
    if (!cards.length) return;
    box.__a3 = 1; box.classList.add('a3');
    var isFlat = flat(), n = cards.length;
    var stage = el('div', 'a3-stage'), ring = el('div', 'a3-ringbox'), dots = el('div', 'a3-dots'), live = el('div', 'a3-live');
    stage.setAttribute('role', 'list'); stage.setAttribute('aria-roledescription', 'carousel');
    stage.setAttribute('aria-label', box.getAttribute('data-label') || 'Accounts'); stage.tabIndex = 0;
    live.setAttribute('aria-live', 'polite'); live.setAttribute('role', 'status');
    cards.forEach(function (c, i) {
      c.classList.add('a3-card'); c.setAttribute('role', 'listitem'); c.tabIndex = -1;
      c.appendChild(el('span', 'a3-dim')); c.appendChild(el('span', 'a3-rim'));
      var r = ringSvg(c); if (r) c.appendChild(r);
      ring.appendChild(c);
      var b = el('button', 'a3-dot'); b.type = 'button'; b.appendChild(el('i'));
      b.setAttribute('aria-label', 'Show ' + (c.getAttribute('data-name') || 'card ' + (i + 1)));
      b.addEventListener('click', function () { go(i); });
      dots.appendChild(b);
    });
    stage.appendChild(el('div', 'a3-floor')); stage.appendChild(ring);
    box.appendChild(stage); box.appendChild(dots); box.appendChild(live);
    var st = { i: 0, pos: 0, vel: 0, raf: 0, drag: null, moved: false, intro: isFlat ? 1 : 0, vis: true, open: false, flat: isFlat };
    box.__a3 = st;

    if (isFlat) { // static, still swipeable: scroll-snap row
      box.classList.add('a3-flat');
      ring.classList.add('a3-row');
      var io0 = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('a3-front'); } }); }, { threshold: .6 }) : null;
      cards.forEach(function (c) { c.classList.add('a3-front'); if (io0) io0.observe(c); });
      dots.hidden = true;
      cards.forEach(function (c) { c.addEventListener('click', function () { openCard(c); }); c.tabIndex = 0; });
      return;
    }

    var W = 0, step = 0, R = 0;
    function measure() {
      W = stage.clientWidth || 360;
      var cw = cards[0].offsetWidth || 250;
      step = Math.min(40, 360 / Math.max(n, 9));         // degrees between neighbours on the cylinder
      R = Math.max(cw * 0.5 / Math.tan(step / 2 * D2R), cw * .9);
      box.style.setProperty('--a3-h', (cards[0].offsetHeight || 260) + 'px');
    }
    function layout() {
      var k = st.intro, e = 1 - Math.pow(1 - k, 3);        // 0 = flung far back (zoom in), 1 = on the ring
      for (var j = 0; j < n; j++) {
        var d = j - st.pos, ad = Math.abs(d), a = d * step * D2R;
        var x = Math.sin(a) * R * .64, z = (Math.cos(a) - 1) * R * 1.5;
        var front = Math.max(0, 1 - ad);
        var s = 1 + front * .1;
        var vis = ad < 2.6;
        var zf = (1 - e) * -700, xf = (1 - e) * d * 90;
        var c = cards[j];
        c.style.transform = 'translate3d(' + (x + xf).toFixed(1) + 'px,0,' + (z + zf + front * 40).toFixed(1) + 'px) rotateY(' + (-d * step * .95).toFixed(2) + 'deg) scale(' + s.toFixed(3) + ')';
        c.style.opacity = vis ? (Math.min(1, e * 1.4) * (1 - Math.max(0, ad - 1.6) * .9)).toFixed(3) : 0;
        c.style.zIndex = 100 - Math.round(ad * 10);
        c.style.setProperty('--a3-fr', front.toFixed(3));
        c.style.pointerEvents = vis && ad < 1.6 ? '' : 'none';
        c.setAttribute('aria-current', j === st.i ? 'true' : 'false');
        c.tabIndex = j === st.i ? 0 : -1;
      }
      ring.style.transform = 'rotateX(' + (-3 - Math.min(6, Math.abs(st.vel) * 2.2)).toFixed(2) + 'deg)';
    }
    function setFront(i, silent) {
      i = Math.max(0, Math.min(n - 1, i));
      if (i === st.i && silent !== 'force') return;
      var prev = cards[st.i]; if (prev) prev.classList.remove('a3-front');
      st.i = i; cards[i].classList.add('a3-front');
      [].forEach.call(dots.children, function (b, k) { b.classList.toggle('on', k === i); b.setAttribute('aria-current', k === i ? 'true' : 'false'); });
      live.textContent = (cards[i].getAttribute('data-name') || 'Card') + ', ' + (i + 1) + ' of ' + n;
      try { box.dispatchEvent(new CustomEvent('acct3d:front', { detail: { index: i, card: cards[i] } })); } catch (e) { /* old */ }
    }
    var target = 0;
    function tick() {
      st.raf = 0;
      if (st.intro < 1) st.intro = Math.min(1, st.intro + 0.028);
      if (!st.drag) {                                       // critically-damped-ish spring to the snap target
        var f = (target - st.pos) * 0.16;
        st.vel = st.vel * 0.72 + f; st.pos += st.vel;
        if (Math.abs(target - st.pos) < .002 && Math.abs(st.vel) < .002) { st.pos = target; st.vel = 0; }
      }
      setFront(Math.round(st.pos));
      layout();
      if (st.drag || st.intro < 1 || st.pos !== target) kick();
    }
    function kick() { if (!st.raf && st.vis && !document.hidden) st.raf = requestAnimationFrame(tick); }
    function go(i) { i = Math.max(0, Math.min(n - 1, i)); target = i; kick(); }
    st.go = go;

    // drag with momentum
    var x0 = 0, p0 = 0, lx = 0, lt = 0, v = 0;
    stage.addEventListener('pointerdown', function (e) {
      if (e.button) return;
      st.drag = true; st.moved = false; x0 = lx = e.clientX; p0 = st.pos; lt = performance.now(); v = 0;
      st.pid = e.pointerId;
    });
    stage.addEventListener('pointermove', function (e) {
      if (!st.drag) return;
      var dx = e.clientX - x0; if (Math.abs(dx) > 6 && !st.moved) { st.moved = true; try { stage.setPointerCapture(st.pid); } catch (x) { /* ok */ } }
      var now = performance.now(), dt = Math.max(1, now - lt);
      v = .8 * v + .2 * ((lx - e.clientX) / (W * .34) / dt * 16); lx = e.clientX; lt = now;
      var raw = p0 - dx / (W * .34);
      st.pos = raw < 0 ? raw * .35 : raw > n - 1 ? (n - 1) + (raw - (n - 1)) * .35 : raw;   // rubber band at the ends
      st.vel = v; kick();
    });
    function end() {
      if (!st.drag) return; st.drag = null;
      target = Math.max(0, Math.min(n - 1, Math.round(st.pos + v * 9)));
      kick(); setTimeout(function () { st.moved = false; }, 30);
    }
    stage.addEventListener('pointerup', end); stage.addEventListener('pointercancel', end);

    cards.forEach(function (c, j) {
      c.addEventListener('click', function (e) {
        if (st.moved) { e.preventDefault(); return; }
        if (j === st.i && Math.abs(st.pos - st.i) < .05) openCard(c); else go(j);
      });
      c.addEventListener('focus', function () { if (j !== st.i) go(j); });
    });
    stage.addEventListener('keydown', function (e) {
      var k = e.key;
      if (k === 'ArrowRight' || k === 'ArrowDown') { go(st.i + 1); e.preventDefault(); }
      else if (k === 'ArrowLeft' || k === 'ArrowUp') { go(st.i - 1); e.preventDefault(); }
      else if (k === 'Home') { go(0); e.preventDefault(); }
      else if (k === 'End') { go(n - 1); e.preventDefault(); }
      else if ((k === 'Enter' || k === ' ') && e.target === stage) { openCard(cards[st.i]); e.preventDefault(); }
    });
    cards.forEach(function (c) { c.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { openCard(c); e.preventDefault(); } }); });

    measure(); setFront(0, 'force'); layout();
    if ('ResizeObserver' in window) new ResizeObserver(function () { measure(); layout(); }).observe(stage);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        st.vis = es[0].isIntersecting;
        box.classList.toggle('a3-in', st.vis);                // arrival: CSS draws the progress ring + the intro flight starts
        if (st.vis) kick();
      }, { threshold: .25 }).observe(box);
    } else { box.classList.add('a3-in'); kick(); }
    document.addEventListener('visibilitychange', function () { if (!document.hidden) kick(); });
    var o3 = box.getAttribute('data-start'); if (o3) { st.pos = target = +o3 || 0; setFront(Math.round(st.pos)); layout(); }
  }

  function openCard(c) {
    if (window.OlyZoom && typeof window.OlyZoom.open === 'function') { try { window.OlyZoom.open(c); return; } catch (e) { /* fall through */ } }
    var on = !c.classList.contains('a3-open');
    [].forEach.call(c.parentNode.querySelectorAll('.a3-open'), function (x) { x.classList.remove('a3-open'); });
    if (on) c.classList.add('a3-open');
    c.setAttribute('aria-expanded', on ? 'true' : 'false');
    c.closest('.a3').classList.toggle('a3-zoomed', on);
  }

  window.ACCT3D = {
    init: init,
    go: function (root, i) { var s = root && root.__a3; if (s && s.go) s.go(i); },
    state: function (root) { var s = root && root.__a3; return s && typeof s === 'object' ? { index: s.i, pos: s.pos, flat: s.flat } : null; }
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { init(); }); else init();
})();
