/* Suds & Scruff's hero: a dog made of about 5,000 hairs on one canvas. Each hair knows its root, its way, its length, how muddy, soapy and wet it is.
 * wash = foam + mud off + wet, dry = foam off + dry + fluff, trim = short and round. Draws only while something changes. */
(function () {
  'use strict';
  var $ = function (i) { return document.getElementById(i); }, host = $('dog'), calm = window.site.calm, cv = document.createElement('canvas'), x = cv.getContext('2d'); if (!x) return;
  cv.setAttribute('aria-hidden', 'true'); host.append(cv);
  var seed = 11, R = function () { return (seed = seed * 16807 % 2147483647) / 2147483647; }, S = 100, H = [], bub = [], tool = 'wash', w = 0, h = 0, k = 1, dpr = 1, run = false, wind = 0, blink = 0, last = 0, auto = null, happy = 0, on = true;
  function inE(px, py, e) { var a = (px - e[0]) / e[2], b = (py - e[1]) / e[3]; return a * a + b * b; }
  /* the dog in a 200 x 200 space: centre x 0, y down. [cx, cy, rx, ry] */
  var BODY = [0, 98, 62, 52], HEAD = [0, 8, 47, 45], MUZ = [0, 29, 25, 19], EAR = [[-45, 6, 15, 36], [45, 6, 15, 36]];
  function hair(px, py, ang, len, layer, tone, wid) { H.push({ x: px, y: py, a: ang, l: len, g: layer, c: tone, w: wid, m: 0, s: 0, wet: 0, t: 1, j: R() * 6.28, f: 1 }); }
  function fill(e, n, layer, f) { for (var i = 0; i < n; i++) { var a = R() * 6.2832, r = Math.sqrt(R()), px = e[0] + Math.cos(a) * r * e[2], py = e[1] + Math.sin(a) * r * e[3], o = f(px, py, Math.cos(a) * r, Math.sin(a) * r); if (o) hair(px, py, o[0] + (R() - .5) * .55, o[1] * (.75 + R() * .5), layer, o[2] + (R() - .5) * .16, o[3] || 1.5); } }
  fill(BODY, 1500, 0, function (px, py, u, v) { return [1.57 + u * -.55 + (v < -.3 ? 0 : 0), 15, u * u > .5 ? .42 : Math.abs(u) < .42 ? .86 : .6, 1.9]; });
  EAR.forEach(function (e, i) { fill(e, 560, 1, function (px, py, u, v) { return [1.57 + (i ? -.18 : .18) - u * .5, 17, .2 + .12 * (v + 1), 1.8]; }); });
  fill(HEAD, 2300, 2, function (px, py, u, v) { if (inE(px, py, [MUZ[0], MUZ[1], MUZ[2] - 3, MUZ[3] - 3]) < 1) return null; var up = v < -.25, blaze = Math.abs(px) < 8 + (v + 1) * 4 && py < 14, eye = Math.min(inE(px, py, [-18, 3, 11, 10]), inE(px, py, [18, 3, 11, 10])) < 1; var a = Math.atan2(v * .9 + .5, u * 1.25); if (up) a = v < -.72 && Math.abs(u) < .5 ? -1.57 + u * 2.1 : Math.atan2(v * .3 + .42, u * 1.4 + (px < 0 ? -.12 : .12)); return [a, eye ? 5 : up ? 16 : 14, blaze ? .95 : eye ? .3 : .44 + .1 * Math.abs(u), 1.6]; });
  fill(MUZ, 950, 3, function (px, py, u, v) { return [Math.atan2(v * .7 + .75, u * 1.7), v < -.4 ? 7 : 12, .96, 1.4]; });
  for (var q = 0; q < 90; q++) { var sd = q % 2 ? 1 : -1, ex = sd * (18 + (R() - .5) * 17); hair(ex, -12 + R() * 3, 1.57 + sd * .75 + (R() - .5) * .5, 7.5, 4, .52 + R() * .2, 1.6); }
  H.forEach(function (o, i) { o.i = i; o.a0 = o.a; o.l0 = o.l; }); H.sort(function (a, b) { return a.g - b.g || a.y - b.y - 0 || a.i - b.i; });
  /* hair falls down, so lower rows are drawn first: the upper ones lie over them */
  H.sort(function (a, b) { return a.g - b.g || b.y - a.y; });
  function muddy() { seed = 77; var P = [[-24, 62, 26], [22, 78, 30], [-4, 108, 34], [-40, 26, 15], [30, -20, 17], [12, 40, 13], [46, 30, 13], [-20, -26, 12], [-48, 96, 22], [44, 112, 24]]; H.forEach(function (o) { var m = 0; P.forEach(function (p) { var d = Math.hypot(o.x - p[0], o.y - p[1]) / p[2]; m = Math.max(m, 1.25 - d); }); o.m = Math.max(0, Math.min(1, m + (R() - .7) * .5 + (o.y > 70 ? .3 : 0))); o.s = 0; o.wet = 0; o.t = 1; o.f = .55; o.a = o.a0 + (R() - .5) * 1.1; }); bub = []; happy = 0; }
  muddy();
  /* colours: c 0..1 from russet to cream, mud pulls to grey-brown, wet darkens */
  var A = [122, 62, 32], B = [205, 128, 74], C = [250, 240, 224], M = [74, 58, 44], cache = {};
  function mix(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
  function col(c, m, wet, sh) { var key = (c * 14 | 0) + ',' + (m * 6 | 0) + ',' + (wet * 4 | 0) + ',' + (sh * 6 | 0), v = cache[key]; if (v) return v; var z = c < .55 ? mix(A, B, c / .55) : mix(B, C, Math.min(1, (c - .55) / .33)); z = mix(z, M, m * .92); var d = (1 - wet * .3) * (.74 + sh * .34); return (cache[key] = 'rgb(' + Math.min(255, z[0] * d | 0) + ',' + Math.min(255, z[1] * d | 0) + ',' + Math.min(255, z[2] * d | 0) + ')'); }
  function layer(g, t) {
    x.lineCap = 'round'; for (var i = 0; i < H.length; i++) { var o = H[i]; if (o.g !== g) continue; var L = o.l * (1 - o.wet * .12) * (.62 + .38 * o.t) * (.9 + .1 * o.f), sway = wind * Math.sin(t * 9 + o.j + o.x * .06) * .32 * o.t, a = o.a + (o.a0 - o.a) * o.f + sway - (o.wet * .5) * (o.a0 - 1.57) * .5, cx = Math.cos(a), cy = Math.sin(a), nx = o.x + cx * L * .55 - cy * L * .12 * (o.i % 2 ? 1 : -1), ny = o.y + cy * L * .55, ex = o.x + cx * L, ey = o.y + cy * L + L * .16;
      x.strokeStyle = col(Math.max(0, Math.min(1, o.c)), o.m, o.wet, (o.i % 7) / 6); x.lineWidth = o.w * (o.wet > .5 ? 1.25 : 1); x.beginPath(); x.moveTo(o.x, o.y); x.quadraticCurveTo(nx, ny, ex, ey); x.stroke(); }
  }
  function under(e, c, grow) { x.fillStyle = c; x.beginPath(); x.ellipse(e[0], e[1], e[2] + grow, e[3] + grow, 0, 0, 7); x.fill(); }
  function face(t) {
    var open = blink > 0 ? Math.abs(blink - .5) * 2 : 1; [-18, 18].forEach(function (ex) { x.fillStyle = '#1c0f0a'; x.beginPath(); x.ellipse(ex, 4, 7.6, 8 * Math.max(.1, open), 0, 0, 7); x.fill(); if (open > .5) { x.fillStyle = '#4a2613'; x.beginPath(); x.ellipse(ex, 5.4, 5.6, 5.6 * open, 0, 0, 7); x.fill(); x.fillStyle = '#0c0604'; x.beginPath(); x.arc(ex, 4.4, 3.7, 0, 7); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(ex + 2.4, 1.2, 2, 0, 7); x.fill(); x.globalAlpha = .55; x.beginPath(); x.arc(ex - 2.6, 7, 1.1, 0, 7); x.fill(); x.globalAlpha = 1; } });
  }
  function nose() {
    if (happy > 0) { x.save(); x.translate(1, 41); x.scale(1, Math.min(1, happy)); x.fillStyle = '#5a1420'; x.beginPath(); x.ellipse(0, -2, 10, 6, 0, 0, 7); x.fill(); x.fillStyle = '#f0808a'; x.beginPath(); x.moveTo(-7, -2); x.quadraticCurveTo(-8.500, 17, 0, 18); x.quadraticCurveTo(8.500, 17, 7, -2); x.fill(); x.strokeStyle = '#cf5b69'; x.lineWidth = 1.2; x.beginPath(); x.moveTo(0, 0); x.lineTo(0, 11); x.stroke(); x.restore(); }
    x.strokeStyle = '#3a211a'; x.lineWidth = 1.8; x.lineCap = 'round'; x.beginPath(); x.moveTo(0, 27); x.lineTo(0, 34); x.moveTo(-13, 36 - happy * 2); x.quadraticCurveTo(-6, 43, 0, 34); x.quadraticCurveTo(6, 43, 13, 36 - happy * 2); x.stroke();
    x.fillStyle = '#17110f'; x.beginPath(); x.moveTo(-10.500, 17.500); x.bezierCurveTo(-10, 13, 10, 13, 10.500, 17.500); x.bezierCurveTo(11, 23, 4, 28.500, 0, 28.500); x.bezierCurveTo(-4, 28.500, -11, 23, -10.500, 17.500); x.fill(); x.fillStyle = 'rgba(255,255,255,.42)'; x.beginPath(); x.ellipse(-3, 17.200, 4.200, 1.500, -.15, 0, 7); x.fill();
  }
  function scarf() { if (happy <= 0) return; x.save(); x.globalAlpha = Math.min(1, happy * 1.6); x.translate(0, 56 + (1 - happy) * -8); x.fillStyle = '#d9362b'; x.beginPath(); x.moveTo(-41, -7); x.quadraticCurveTo(0, 16, 41, -7); x.quadraticCurveTo(42, 4, 34, 8); x.quadraticCurveTo(14, 20, 0, 42); x.quadraticCurveTo(-14, 20, -34, 8); x.quadraticCurveTo(-42, 4, -41, -7); x.fill(); x.fillStyle = '#fff'; [[-18, 9], [0, 13], [18, 9], [-8, 22], [8, 22], [0, 31], [-29, 3], [29, 3]].forEach(function (d) { x.beginPath(); x.arc(d[0], d[1], 2, 0, 7); x.fill(); }); x.restore(); }
  function paint(t) {
    x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, cv.width, cv.height); x.setTransform(k * dpr, 0, 0, k * dpr, w / 2 * dpr, (h - 118 * k) * dpr);
    under(BODY, '#8a5230', 1); layer(0, t); scarf(); EAR.forEach(function (e) { under(e, '#6b3a20', 0); }); layer(1, t); under(HEAD, '#8f5733', 0); layer(2, t); face(t); under(MUZ, '#d9cbb6', -3); layer(3, t); nose(); layer(4, t);
    for (var i = 0; i < bub.length; i++) { var b = bub[i], g = x.createRadialGradient(b.x - b.r * .35, b.y - b.r * .4, b.r * .05, b.x, b.y, b.r); g.addColorStop(0, 'rgba(255,255,255,' + b.o + ')'); g.addColorStop(.6, 'rgba(240,250,255,' + b.o * .82 + ')'); g.addColorStop(.93, 'rgba(168,214,236,' + b.o * .8 + ')'); g.addColorStop(1, 'rgba(255,255,255,' + b.o * .9 + ')'); x.fillStyle = g; x.beginPath(); x.arc(b.x, b.y, b.r, 0, 7); x.fill(); }
  }
  function sum(f) { var a = 0; for (var i = 0; i < H.length; i++) a += H[i][f]; return a / H.length; }
  var SAY = { wash: 'Rub the mud off.', dry: 'Now blow him dry.', trim: 'Last bit: round him off.' };
  function state() { var m = sum('m'), wet = sum('wet'), t = sum('t'); return { clean: m < .035, dry: wet < .06 && bub.length < 6, neat: t < .3 }; }
  function words() { var s = state(), m = s.clean && s.dry && s.neat ? 'Look at him. Same dog.' : s.clean && !s.dry ? (tool === 'dry' ? 'Keep going, he likes this.' : 'Clean. Pick Dry.') : s.clean && s.dry ? (tool === 'trim' ? SAY.trim : 'Fluffy. Pick Trim.') : tool === 'wash' ? SAY.wash : 'He is still muddy. Wash first.'; if (m !== $('say').textContent) $('say').textContent = m; $('all').textContent = s.clean && s.dry && s.neat ? 'Find another puddle' : 'Do it for me'; return s; }
  function rub(px, py, r, T, pw) {
    pw = pw || 1; for (var i = 0; i < H.length; i++) { var o = H[i], d = Math.hypot(o.x + Math.cos(o.a) * 5 - px, o.y + Math.sin(o.a) * 5 - py); if (d > r) continue; var f = (1 - d / r) * pw;
      if (T === 'wash') { o.m = Math.max(0, o.m - f * .22); o.wet = Math.min(1, o.wet + f * .3); if (R() < f * .02 && bub.length < 260) bub.push({ x: o.x + (R() - .5) * 6, y: o.y + (R() - .5) * 6, r: 1, to: 2.500 + R() * R() * 8, o: .92, v: 0 }); }
      else if (T === 'dry') { o.wet = Math.max(0, o.wet - f * .2); if (o.m < .1) o.f = Math.min(1, o.f + f * .16); wind = Math.min(1, wind + .003); }
      else if (T === 'trim' && o.wet < .3) { o.t = Math.max(0, o.t - f * .22); o.f = Math.min(1, o.f + f * .1); } }
    if (T !== 'wash') for (i = bub.length - 1; i >= 0; i--) { var b = bub[i]; if (Math.hypot(b.x - px, b.y - py) < r * 1.15) { if (T === 'dry') { b.v = b.v || 20 + R() * 50; b.vx = (b.x - px) * 1.5 + 20; } } }
  }
  var path = 0;
  function step(t) {
    run = false; if (!on || document.hidden || !w) { last = 0; return; } var dt = Math.min(.05, last ? (t - last) / 1000 : .016), go = false; last = t; t /= 1000;
    if (auto) { go = true; path += dt * (calm ? 99 : 1); var T = path < 1.8 ? 'wash' : path < 3.3 ? 'dry' : 'trim'; if (T !== tool) pick(T, true); for (var i = 0; i < 9; i++) { var u = R(), v = R(); rub(-60 + u * 120, -40 + v * 175, 44, T, calm ? 9 : 1.25); } if (path > 4.9 || calm) { H.forEach(function (o) { o.m = 0; o.wet = 0; o.f = 1; o.t = Math.min(o.t, .12); }); bub.length = 0; auto = null; } words(); }
    for (i = bub.length - 1; i >= 0; i--) { var b = bub[i]; if (b.r < b.to) { b.r = Math.min(b.to, b.r + dt * 26); go = true; } if (b.v) { b.x += b.vx * dt; b.y -= b.v * dt; b.o -= dt * 1.5; go = true; if (b.o <= 0) bub.splice(i, 1); } }
    if (wind > 0) { if (tool !== 'dry' || !hold) wind = Math.max(0, wind - dt * 1.4); go = true; }
    var s = state(), H2 = s.clean && s.dry && s.neat ? 1 : 0; if (happy !== H2) { happy = calm ? H2 : H2 > happy ? Math.min(1, happy + dt * 3.500) : Math.max(0, happy - dt * 6); go = true; }
    if (blink > 0) { blink = Math.max(0, blink - dt * 5); go = true; }
    paint(t); host.classList.add('on'); if (go || hold) kick(); else last = 0;
  }
  function kick() { if (!run) { run = true; requestAnimationFrame(step); } }
  function pick(T, quiet) { tool = T; [].forEach.call($('tools').children, function (b) { b.setAttribute('aria-pressed', b.dataset.t === T); }); if (!quiet) { auto = null; words(); kick(); } }
  $('tools').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) pick(b.dataset.t); });
  $('all').addEventListener('click', function () { var s = state(); if (s.clean && s.dry && s.neat) { muddy(); pick('wash'); return; } auto = true; path = s.clean ? s.dry ? 3.300 : 1.800 : 0; kick(); });
  var hold = null; function at(e) { var r = cv.getBoundingClientRect(); return [(e.clientX - r.left - w / 2) / k, (e.clientY - r.top - (h - 118 * k)) / k]; }
  function drag(e) { var l = e.getCoalescedEvents ? e.getCoalescedEvents() : [e]; (l.length ? l : [e]).forEach(function (z) { var p = at(z), d = hold.p ? Math.max(1, Math.ceil(Math.hypot(p[0] - hold.p[0], p[1] - hold.p[1]) / 12)) : 1; for (var i = 1; i <= d; i++) { var q = hold.p ? [hold.p[0] + (p[0] - hold.p[0]) * i / d, hold.p[1] + (p[1] - hold.p[1]) * i / d] : p; rub(q[0], q[1], 25, tool, 1.300); } hold.p = p; }); words(); kick(); }
  function onDog(p) { return Math.min(inE(p[0], p[1], [0, 98, 80, 70]), inE(p[0], p[1], [0, 10, 76, 66])) <= 1; }
  /* a finger on the dog works on the dog; beside him, or once he is done, it scrolls the page */
  cv.addEventListener('touchstart', function (e) { var s = state(); if (e.touches.length === 1 && !(s.clean && s.dry && s.neat) && onDog(at(e.touches[0]))) e.preventDefault(); }, { passive: false });
  cv.addEventListener('pointerdown', function (e) { var p = at(e); if (!onDog(p)) return; auto = null; hold = { id: e.pointerId }; cv.setPointerCapture(e.pointerId); if (inE(p[0], p[1], HEAD) < 1) blink = 1; drag(e); });
  cv.addEventListener('pointermove', function (e) { if (hold && hold.id === e.pointerId) drag(e); }); ['pointerup', 'pointercancel'].forEach(function (n) { cv.addEventListener(n, function () { hold = null; kick(); }); });
  new ResizeObserver(function () { w = host.clientWidth; h = host.clientHeight; dpr = Math.min(devicePixelRatio || 1, 2); cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); k = Math.min(w / 166, h / 176); kick(); }).observe(host);
  new IntersectionObserver(function (e) { on = e[e.length - 1].isIntersecting; if (on) kick(); }).observe(host); document.addEventListener('visibilitychange', kick); words(); kick();
})();
